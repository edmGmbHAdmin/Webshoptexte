const { chromium } = require('playwright');

class PlaywrightMCPServer {
  constructor() {
    this.browser = null;
    this.page = null;
    this.context = null;
  }

  async initialize() {
    // Browser mit optimierten Einstellungen für Scraping
    const headless = String(process.env.PLAYWRIGHT_HEADLESS || 'true').toLowerCase() !== 'false';
    this.browser = await chromium.launch({
      headless,
      args: [
        '--no-sandbox',
        '--disable-setuid-sandbox',
        '--disable-blink-features=AutomationControlled',
        '--disable-dev-shm-usage'
      ]
    });
    
    // Context mit User-Agent und Viewport
    this.context = await this.browser.newContext({
      userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
      viewport: { width: 1920, height: 1080 },
      locale: 'de-DE',
      timezoneId: 'Europe/Berlin'
    });
    
    this.page = await this.context.newPage();
    
    // Anti-bot detection umgehen
    await this.context.addInitScript(() => {
      try {
        Object.defineProperty(navigator, 'webdriver', { get: () => false });
        Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
        Object.defineProperty(navigator, 'languages', { get: () => ['de-DE', 'de'] });
      } catch (_) {}
    });
  }

  async navigate(url, options = {}) {
    try {
      const response = await this.page.goto(url, {
        waitUntil: options.waitUntil || 'networkidle',
        timeout: options.timeout || Number(process.env.PLAYWRIGHT_TIMEOUT || 30000)
      });
      
      return {
        status: response.status(),
        url: response.url(),
        headers: response.headers()
      };
    } catch (error) {
      throw new Error(`Navigation failed: ${error.message}`);
    }
  }

  async screenshot(options = {}) {
    const path = options.path || `screenshot_${Date.now()}.png`;
    const type = options.type || 'png';
    const shot = { path, fullPage: options.fullPage !== false, type };
    if (type === 'jpeg' && typeof options.quality === 'number') {
      shot.quality = options.quality;
    }
    return await this.page.screenshot(shot);
  }

  async click(selector, options = {}) {
    try {
      await this.page.waitForSelector(selector, {
        timeout: options.timeout || 5000
      });
      await this.page.click(selector, options);
    } catch (error) {
      throw new Error(`Click failed for ${selector}: ${error.message}`);
    }
  }

  async fill(selector, value, options = {}) {
    try {
      await this.page.waitForSelector(selector, {
        timeout: options.timeout || 5000
      });
      await this.page.fill(selector, value);
    } catch (error) {
      throw new Error(`Fill failed for ${selector}: ${error.message}`);
    }
  }

  async evaluate(script) {
    try {
      return await this.page.evaluate(script);
    } catch (error) {
      throw new Error(`Evaluate failed: ${error.message}`);
    }
  }

  async waitForSelector(selector, options = {}) {
    return await this.page.waitForSelector(selector, {
      timeout: options.timeout || 30000,
      state: options.state || 'visible'
    });
  }

  async selectOption(selector, value) {
    return await this.page.selectOption(selector, value);
  }

  async hover(selector) {
    return await this.page.hover(selector);
  }

  async scrollTo(x, y) {
    return await this.page.evaluate((x, y) => {
      window.scrollTo(x, y);
    }, x, y);
  }

  async getCookies() {
    return await this.context.cookies();
  }

  async setCookies(cookies) {
    return await this.context.addCookies(cookies);
  }

  async setExtraHTTPHeaders(headers) {
    return await this.page.setExtraHTTPHeaders(headers);
  }

  async pdf(options = {}) {
    return await this.page.pdf({
      format: options.format || 'A4',
      path: options.path || `export_${Date.now()}.pdf`,
      printBackground: options.printBackground !== false
    });
  }

  async cleanup() {
    if (this.context) {
      await this.context.close();
    }
    if (this.browser) {
      await this.browser.close();
    }
  }

  // MCP Protocol Implementation
  async handleRequest(request) {
    const { method, params } = request;
    
    switch (method) {
      case 'navigate':
        return await this.navigate(params.url, params.options);
      
      case 'screenshot':
        return await this.screenshot(params.options);
      
      case 'click':
        return await this.click(params.selector, params.options);
      
      case 'fill':
        return await this.fill(params.selector, params.value, params.options);
      
      case 'evaluate':
        return await this.evaluate(params.script);
      
      case 'waitForSelector':
        return await this.waitForSelector(params.selector, params.options);
      
      case 'selectOption':
        return await this.selectOption(params.selector, params.value);
      
      case 'hover':
        return await this.hover(params.selector);
      
      case 'scrollTo':
        return await this.scrollTo(params.x, params.y);
      
      case 'getCookies':
        return await this.getCookies();
      
      case 'setCookies':
        return await this.setCookies(params.cookies);
      
      case 'setExtraHTTPHeaders':
        return await this.setExtraHTTPHeaders(params.headers);
      
      case 'pdf':
        return await this.pdf(params.options);
      
      default:
        throw new Error(`Unknown method: ${method}`);
    }
  }
  }

  // Start MCP Server
  const server = new PlaywrightMCPServer();

async function start() {
  try {
    await server.initialize();
    console.log('Playwright MCP Server started successfully');
    
    // Handle shutdown
    process.on('SIGINT', async () => {
      console.log('Shutting down...');
      await server.cleanup();
      process.exit(0);
    });
    
    // HTTP-RPC Endpunkte übernehmen die Requests

    // Lightweight HTTP health endpoint (for Docker HEALTHCHECK)
    const http = require('http');
    const port = Number(process.env.PORT || 3000);
    const srv = http.createServer(async (req, res) => {
      if (req.url === '/health') {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ status: 'ok' }));
      } else if (req.method === 'POST' && req.url === '/rpc') {
        try {
          let body = '';
          req.on('data', chunk => { body += chunk; });
          req.on('end', async () => {
            try {
              const payload = JSON.parse(body || '{}');
              const result = await server.handleRequest({ method: payload.method, params: payload.params || {} });
              res.writeHead(200, { 'Content-Type': 'application/json' });
              res.end(JSON.stringify({ ok: true, result }));
            } catch (e) {
              console.error('RPC error:', e);
              res.writeHead(500, { 'Content-Type': 'application/json' });
              res.end(JSON.stringify({ ok: false, error: String(e.message || e) }));
            }
          });
        } catch (e) {
          res.writeHead(500, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ ok: false, error: String(e.message || e) }));
        }
      } else {
        res.writeHead(200, { 'Content-Type': 'text/plain' });
        res.end('MCP Playwright server');
      }
    });
    srv.listen(port, () => console.log(`Health endpoint on :${port}`));
  } catch (error) {
    console.error('Failed to start server:', error);
    process.exit(1);
  }
}

start();
