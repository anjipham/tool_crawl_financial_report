# tool_crawl_financial_report

A Python tool to crawl financial reports (BCTC, BCTN) from Vietstock and save them into organized folders by company.

## Features

- Crawl list of financial reports (BCTC - tài chính, BCTN - kiểm soát nội bộ) for a given list of stock symbols.
- Download PDF reports for a specified year.
- Save each company's reports into a dedicated folder named after the company's masked code (as provided in the input Excel file).
- Generate a result Excel file marking which reports were found (`yes`) for each company.
- Uses Selenium with Chrome in headless mode for robust page interaction.
- Configurable via environment variables (ChromeDriver path, timeout, etc.) to avoid hardcoding.
- Structured logging for easy debugging and monitoring.
- Designed to be imported as a module or run via CLI.

## Quick Start

1. Clone the repository and set up the environment:
   ```bash
   git clone https://github.com/anjipham/tool_crawl_financial_report.git
   cd tool_crawl_financial_report
   python3 -m venv venv
   source venv/bin/activate
   pip install -e .
   ```

2. Create a sample stock list (or use your own):
   ```bash
   python -c "
   import pandas as pd
   sample_data = {
       'Mã CK Stockbiz + Vietstock': ['VIC', 'VHM', 'FPT'],
       'Mã công ty': ['VIC', 'VHM', 'FPT']
   }
   df = pd.DataFrame(sample_data)
   df.to_excel('sample_stock_list.xlsx', index=False)
   print('Created sample_stock_list.xlsx')
   print(df)
   ```

3. Run the crawler (this will attempt to download real reports from Vietstock):
   ```bash
   python -m crawler --excel sample_stock_list.xlsx --year 2023
   ```

   Note: This will create company folders in `./downloads` and save a `result.xlsx` file.

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/anjipham/tool_crawl_financial_report.git
   cd tool_crawl_financial_report
   ```

2. (Optional) Create a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Ensure ChromeDriver is installed and accessible. Set the path via environment variable `CHROMEDRIVER_PATH` or modify the default in `crawler/config.py`.

## Usage

### As a module

```python
from crawler import crawl_financial_reports

crawl_financial_reports(
    excel_path="path/to/stock_list.xlsx",
    stock_column="Mã CK Stockbiz + Vietstock",
    company_code_column="Mã công ty",  # column index or name used for folder naming
    year="2023",
    output_folder="./downloads",
    result_excel="result.xlsx"
)
```

### Command-line interface

```bash
python -m crawler --excel path/to/stock_list.xlsx \
    --stock-column "Mã CK Stockbiz + Vietstock" \
    --company-column "Mã công ty" \
    --year 2023 \
    --output-folder ./downloads \
    --result-excel result.xlsx
```

### Environment variables

| Variable | Description | Default |
|----------|-------------|---------|
| `CHROMEDRIVER_PATH` | Absolute path to ChromeDriver executable | `/usr/bin/chromedriver` |
| `SELENIUM_TIMEOUT` | Seconds to wait for page elements | `8` |
| `HEADLESS` | Run Chrome in headless mode (`true`/`false`) | `true` |
| `LOG_LEVEL` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) | `INFO` |
| `DEFAULT_YEAR` | Default year to filter reports | `2021` |
| `DEFAULT_STOCK_COLUMN` | Default stock column name | `Mã CK Stockbiz + Vietstock` |
| `DEFAULT_COMPANY_COLUMN` | Default company column name | `Mã công ty` |

Example:
```bash
export CHROMEDRIVER_PATH=/path/to/chromedriver
export SELENIUM_TIMEOUT=10
python -m crawler ...
```

## Configuration

Configuration values are loaded from environment variables with sensible defaults. See `crawler/config.py` for details.

## Testing

Run the test suite with pytest:

```bash
pip install pytest pytest-mock
pytest
```

## Project Structure

```
tool_crawl_financial_report/
├── crawler/
│   ├── __init__.py
│   ├── __main__.py          # CLI entry point
│   ├── config.py            # Configuration (env vars)
│   ├── core.py              # Main crawling logic
│   └── utils.py             # Helper functions (file I/O, logging)
├── tests/
│   ├── test_core.py
│   └── test_utils.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Contributing

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/awesome-feature`).
3. Commit your changes.
4. Push to the branch (`git push origin feature/awesome-feature`).
5. Open a Pull Request.

## License

MIT © Anji Pham