# Webshoptexte Generator

A multi-agent system for generating high-quality, SEO-optimized product descriptions for webshops in German.

## Overview

The Webshoptexte Generator uses a coordinated team of AI agents to analyze products, research keywords, write compelling descriptions, and optimize content for search engines. The system is designed for scalability, quality, and efficiency.

## Key Features

- **Multi-Agent Architecture**: Specialized agents for different tasks
- **SEO Optimization**: Built-in keyword research and optimization
- **Quality Assurance**: Automated grammar, spelling, and uniqueness checks
- **Scalable Processing**: Handle bulk product catalogs efficiently
- **Customizable Templates**: Adapt to different industries and brands
- **Real-time Monitoring**: Track progress and performance metrics

## Quick Start

### Prerequisites

- Python 3.9 or higher
- PostgreSQL 12+
- Redis 6+
- Docker (optional)

### Installation

```bash
# Clone the repository
git clone https://github.com/your-org/webshoptexte-generator.git
cd webshoptexte-generator

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up configuration
cp config/example.env .env
# Edit .env with your settings

# Initialize database
python scripts/init_db.py
```

### Basic Usage

```python
from src.core.project_manager import ProjectManager

# Initialize the project manager
pm = ProjectManager()

# Process a single product
product_data = {
    "id": "12345",
    "name": "Premium Coffee Maker",
    "category": "Kitchen Appliances",
    "features": ["1.5L capacity", "Programmable timer", "Auto shut-off"],
    "price": 89.99
}

result = pm.process_product(product_data)
print(result.description)
```

## Architecture

The system consists of specialized agents:

1. **Project Manager**: Orchestrates the entire workflow
2. **Product Analyzer**: Extracts and validates product information
3. **Keyword Researcher**: Identifies optimal SEO keywords
4. **Content Writer**: Creates engaging product descriptions
5. **SEO Optimizer**: Enhances content for search engines
6. **Quality Checker**: Ensures content quality and uniqueness

## Configuration

See `config/agents_config.yaml` for detailed agent configuration options.

## Documentation

- [Project Plan](PROJECT_PLAN.md) - Comprehensive project planning document
- [API Documentation](docs/api/) - Detailed API reference
- [User Guides](docs/guides/) - Step-by-step tutorials

## Contributing

Please read our contributing guidelines before submitting pull requests.

## License

This project is proprietary software. See LICENSE file for details.

## Support

For questions and support, please contact the development team.