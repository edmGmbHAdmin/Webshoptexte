import argparse
import json
import os
import re
import sys
import time
from typing import Any, Dict, Optional

try:
    from scripts.mcp_client import MCPClient
except Exception:
    from mcp_client import MCPClient  # type: ignore

# Default starting product page (baked-in base URL)
DEFAULT_BASE_PRODUCT_URL = (
    'https://medias.schaeffler.de/de/produkt/rotary/waelz--und-gleitlager/kugellager/rillenkugellager/6205-c%3ev/p/1638156'
)


def handle_initial_pages(mcp: MCPClient) -> None:
    try:
        # Country chooser (Playwright selector; ignored if missing)
        mcp.click('a:has-text("Germany")', 3000)
        time.sleep(2)
    except Exception:
        pass
    try:
        # Cookie banner
        mcp.click('#onetrust-accept-btn-handler', 3000)
        time.sleep(1)
    except Exception:
        pass


def is_product_page(mcp: MCPClient, designation: str) -> bool:
    try:
        href = mcp.evaluate('location.href') or ''
        title = mcp.evaluate('document.title') or ''
        htext = mcp.evaluate("(function(){const h=document.querySelector('h1,h2');return h?h.innerText:''})()") or ''
        def norm(s: str) -> str:
            return ''.join(ch for ch in (s or '').lower() if ch.isalnum())
        nd = norm(designation)
        if nd and not (nd in norm(str(title)) or nd in norm(str(href)) or nd in norm(str(htext))):
            return False
        if '/produkt/' in str(href):
            return True
        return bool(mcp.evaluate("document.querySelectorAll('table tr, dl dt').length > 3"))
    except Exception:
        return False


def navigate_to_product(mcp: MCPClient, designation: str, lang: str = 'de', start_url: Optional[str] = None) -> Optional[str]:
    base_url = start_url or f'https://medias.schaeffler.com/{lang}/'
    try:
        base_url = re.sub(r"\s+", "", base_url)
    except Exception:
        pass

    try:
        mcp.navigate(base_url, 'networkidle', 90000)
        handle_initial_pages(mcp)

        # Try header search input first
        try:
            search_input_selector = '#searchBoxInput'
            mcp.wait_for(search_input_selector, 8000)
            mcp.evaluate(f'document.querySelector("{search_input_selector}").value = {json.dumps(designation)}')
            mcp.evaluate(f'document.querySelector("{search_input_selector}").dispatchEvent(new Event("input",{{bubbles:true}}))')
        except Exception:
            # Fallback: generic search input candidates
            q = json.dumps(designation)
            js_fill = (
                "(function(q){\n"
                "  const sels=['#searchBoxInput','input[type=search]','input[placeholder*=\"Suchen\" i]','input[name*=\"search\" i]'];\n"
                "  let inp=null; for(const s of sels){inp=document.querySelector(s); if(inp) break;}\n"
                "  if(!inp) return false;\n"
                "  inp.focus(); inp.value=q;\n"
                "  inp.dispatchEvent(new Event('input',{bubbles:true}));\n"
                "  inp.dispatchEvent(new Event('change',{bubbles:true}));\n"
                "  return true;\n"
                ")(" + q + ")"
            )
            mcp.evaluate(js_fill)

        # Click search submit (with fallbacks)
        clicked = False
        for sel in ['#searchBoxSubmit', 'form[action*="search"] button[type="submit"]', 'button[type="submit"]', 'button[aria-label*="such" i]', 'button[aria-label*="search" i]']:
            try:
                mcp.click(sel, 2000)
                clicked = True
                break
            except Exception:
                continue
        if not clicked:
            # Submit via Enter key
            js_enter = (
                "(function(){\n"
                "  const e=document.activeElement; if(!e) return false;\n"
                "  const kd=new KeyboardEvent('keydown',{key:'Enter',keyCode:13,which:13,bubbles:true});\n"
                "  const ku=new KeyboardEvent('keyup',{key:'Enter',keyCode:13,which:13,bubbles:true});\n"
                "  e.dispatchEvent(kd); e.dispatchEvent(ku); return true;\n"
                "})()"
            )
            try:
                mcp.evaluate(js_enter)
            except Exception:
                pass

        time.sleep(5)

        # Find best-matching product link in results
        any_product_link = 'a[href*="/produkt/"]'
        mcp.wait_for(any_product_link, 15000)
        q = json.dumps(designation)
        js_pick = (
            "(function(des){\n"
            "  function norm(s){return (s||'').toLowerCase().replace(/[^a-z0-9]+/g,'');}\n"
            "  const nd=norm(des);\n"
            "  const as=[...document.querySelectorAll('a[href*=\"/produkt/\"]')];\n"
            "  let best=null;\n"
            "  for(const a of as){const t=norm(a.textContent||''); if(nd && t.includes(nd)){best=a; break;}}\n"
            "  if(!best) best = as[0] || null;\n"
            "  return best?best.href:null;\n"
            ")(" + q + ")"
        )
        href = mcp.evaluate(js_pick)
        if not href:
            raise RuntimeError('No product link found in search results')

        mcp.navigate(href, 'networkidle', 60000)
        if is_product_page(mcp, designation):
            return mcp.evaluate('location.href')

    except Exception as e:
        print(f"Could not navigate to product page for {designation}: {e}")
        try:
            sanitized_name = re.sub(r'[^A-Za-z0-9_.-]+', '_', designation).strip('_')
            mcp.screenshot(f'output/{sanitized_name}_error.png')
            print(f"Saved error screenshot to output/{sanitized_name}_error.png")
        except Exception as se:
            print(f"Could not save screenshot: {se}")

    return None


def main():
    ap = argparse.ArgumentParser(description='FAG (Medias) Produktsuche + Artikelseite scrapen.')
    ap.add_argument('--query', required=True, help='Bezeichnung, z. B. 6205-C>V')
    ap.add_argument('--mcp-url', default=os.environ.get('MCP_URL', 'http://localhost:3000'))
    ap.add_argument('--lang', default='de', help='Sprachpfad (de|en)')
    ap.add_argument('--start-url', default=None, help='Optionale Start-Produkt-URL. Standard ist eine feste FAG-Produktseite.')
    ap.add_argument('--out', default=None, help='Pfad zum Speichern der JSON-Ergebnisse')
    args = ap.parse_args()

    mcp = MCPClient(args.mcp_url)
    try:
        mcp.set_headers({'Accept-Language': 'de-DE,de;q=0.9', 'DNT': '1'})
    except Exception:
        pass

    start_url = args.start_url or DEFAULT_BASE_PRODUCT_URL
    href = navigate_to_product(mcp, args.query, lang=args.lang, start_url=start_url)
    if not href:
        print(json.dumps({"error": "product page not found", "query": args.query}))
        raise SystemExit(2)

    print(f"Extracting data from {href}...")

    extraction_script = """
    (async () => {
        const results = {
            designation: null,
            image_url: null,
            technical_data: {},
            properties: [],
            downloads: [],
        };
        const addData = (map, key, value) => {
            const k = (key || '').trim();
            const v = (value || '').trim();
            if (k && v) { map[k] = v; }
        };

        const h1 = document.querySelector('h1');
        if (h1) { results.designation = h1.innerText.trim(); }

        const img = document.querySelector('img.scha__pdp__main-image');
        if(img) { results.image_url = img.src; }

        // Prefer the known container, then fall back to any tables/dl
        let before = Object.keys(results.technical_data).length;
        document.querySelectorAll('._tableContainer_1kphq_1 table tr').forEach(tr => {
            const cells = tr.querySelectorAll('td');
            if (cells.length >= 2) {
                const key = (cells[0].innerText || '').trim();
                const value = (cells[1].innerText || '').trim();
                addData(results.technical_data, key, value);
                if (cells.length >= 3 && cells[2].innerText.trim()) {
                    addData(results.technical_data, key + ' Description', cells[2].innerText);
                }
            }
        });
        if (Object.keys(results.technical_data).length === before) {
            document.querySelectorAll('table tr').forEach(tr => {
                const cells = tr.querySelectorAll('td,th');
                if (cells.length >= 2) {
                    const key = (cells[0].innerText || '').trim();
                    const value = (cells[1].innerText || '').trim();
                    addData(results.technical_data, key, value);
                }
            });
        }
        // Also try definition lists
        document.querySelectorAll('dl').forEach(dl => {
            const dts = dl.querySelectorAll('dt');
            dts.forEach(dt => {
                const dd = dt.nextElementSibling;
                if (dd && dd.tagName.toLowerCase() === 'dd') {
                    addData(results.technical_data, dt.innerText, dd.innerText);
                }
            });
        });

        const prop_section = document.querySelector('.scha__characteristics');
        if (prop_section) {
            prop_section.scrollIntoView({ block: 'center', inline: 'center' });
            await new Promise(r => setTimeout(r, 300));
            const prop_icons = prop_section.querySelectorAll('.scha__characteristics__item-list img');
            for (const icon of prop_icons) {
                icon.dispatchEvent(new MouseEvent('mouseover', { bubbles: true, cancelable: true, view: window }));
                await new Promise(r => setTimeout(r, 300));
                let tooltip_text = '';
                const tooltip = document.querySelector('div[role="tooltip"]');
                if (tooltip && tooltip.innerText) {
                    tooltip_text = tooltip.innerText.trim();
                }
                if (!tooltip_text) { tooltip_text = icon.getAttribute('alt') || ''; }
                results.properties.push({ icon_src: icon.src, description: tooltip_text.trim() });
                icon.dispatchEvent(new MouseEvent('mouseout', { bubbles: true, cancelable: true, view: window }));
                await new Promise(r => setTimeout(r, 50));
            }
        }

        document.querySelectorAll('a.scha__pdp__pdf-link').forEach(link => {
            let href = link.getAttribute('href');
            if (href) {
                try { href = new URL(href, window.location.origin).href; } catch(e) {}
                results.downloads.push({
                    text: (link.innerText || '').trim(),
                    url: href
                });
            }
        });

        return results;
    })()
    """

    try:
        data = mcp.evaluate(extraction_script)
        data['url'] = href
        data['query'] = args.query

        if 'properties' in data:
            data['properties'] = [p for p in data['properties'] if p.get('description')]

        if args.out:
            with open(args.out, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f'Successfully extracted data and saved to {args.out}')
        else:
            print(json.dumps(data, ensure_ascii=False, indent=2))

    except Exception as e:
        print(f"Error during data extraction: {e}", file=sys.stderr)
        mcp.screenshot('output/error_screenshot.png')
        print("An error screenshot has been saved to output/error_screenshot.png", file=sys.stderr)
        raise SystemExit(1)

if __name__ == '__main__':
    main()

