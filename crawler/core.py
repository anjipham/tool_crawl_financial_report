"""Core crawling logic for financial reports.

This module contains the main functions for crawling and downloading financial reports
from Vietstock. It is designed to be used both as a module and via the command-line
interface.
"""
import os
import re
import logging
import time
import pandas as pd
from typing import List, Tuple, Optional
from datetime import datetime
from selenium import webdriver
from selenium.webdriver import Chrome
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as ec
from selenium.common.exceptions import TimeoutException, WebDriverException
import requests
from tqdm import tqdm
from bs4 import BeautifulSoup

from .config import config
from .utils import setup_logging, create_driver, sanitize_filename

# Initialize logger
logger = logging.getLogger(__name__)


def crawl_financial_reports(
    excel_path: str,
    stock_column: str = None,
    company_column: str = None,
    year: str = None,
    output_folder: str = "./downloads",
    result_excel: str = "result.xlsx"
) -> Tuple[bool, str]:
    """
    Crawl financial reports (BCTC and BCTN) for a list of stocks and download them.

    Args:
        excel_path: Path to the Excel file containing stock list.
        stock_column: Column name or index for stock symbols. If None, uses config default.
        company_column: Column name or index for company codes (used for folder naming). 
                       If None, uses config default.
        year: Year to filter reports (e.g., "2023"). If None, uses config default.
        output_folder: Base directory where company folders will be created.
        result_excel: Name of the Excel file to save results (will be placed in output_folder).

    Returns:
        Tuple of (success: bool, message: str)
    """
    # Use defaults from config if not provided
    stock_column = stock_column or config.default_stock_column
    company_column = company_column or config.default_company_column
    year = year or config.default_year

    logger.info(f"Starting financial report crawl for year {year}")
    logger.info(f"Reading stock list from {excel_path}")

    try:
        # Read Excel file
        df = pd.read_excel(excel_path)
    except Exception as e:
        logger.error(f"Failed to read Excel file: {e}")
        return False, f"Failed to read Excel file: {e}"

    # Validate columns exist
    if stock_column not in df.columns:
        logger.error(f"Stock column '{stock_column}' not found in Excel file")
        return False, f"Stock column '{stock_column}' not found in Excel file"
    if company_column not in df.columns:
        logger.error(f"Company column '{company_column}' not found in Excel file")
        return False, f"Company column '{company_column}' not found in Excel file"

    # Ensure output folder exists
    os.makedirs(output_folder, exist_ok=True)
    result_path = os.path.join(output_folder, result_excel)

    # Initialize Selenium driver
    logger.info("Initializing Selenium WebDriver")
    driver = None
    try:
        driver = create_driver()
    except Exception as e:
        logger.error(f"Failed to initialize WebDriver: {e}")
        return False, f"Failed to initialize WebDriver: {e}"

    # Add result columns if they don't exist
    bctc_col = "BCTC_Found"
    bctn_col = "BCTN_Found"
    if bctc_col not in df.columns:
        df[bctc_col] = ""
    if bctn_col not in df.columns:
        df[bctn_col] = ""

    # Process each stock
    total_stocks = len(df)
    logger.info(f"Processing {total_stocks} stocks")

    for idx, row in tqdm(df.iterrows(), total=total_stocks, desc="Processing stocks"):
        stock_symbol = str(row[stock_column]).strip()
        company_code = str(row[company_column]).strip()

        if not stock_symbol or stock_symbol.lower() == "nan":
            logger.warning(f"Skipping row {idx}: empty stock symbol")
            continue
        if not company_code or company_code.lower() == "nan":
            logger.warning(f"Skipping row {idx}: empty company code")
            continue

        # Create company folder
        company_folder = os.path.join(output_folder, sanitize_filename(company_code))
        os.makedirs(company_folder, exist_ok=True)
        logger.debug(f"Processing stock {stock_symbol} (company: {company_code})")

        # Initialize download links list for this stock
        links_to_download = []
        bctc_found = False
        bctn_found = False

        try:
            # --- Crawl BCTC (doctype=1) ---
            bctc_url = f"https://finance.vietstock.vn//{stock_symbol}/tai-tai-lieu.htm?doctype=1"
            logger.debug(f"Fetching BCTC page: {bctc_url}")
            driver.get(bctc_url)

            try:
                wait = WebDriverWait(driver, config.selenium_timeout)
                wait.until(ec.presence_of_element_located((By.CLASS_NAME, "text-link")))
                logger.debug("BCTC page loaded successfully")
            except TimeoutException:
                logger.warning(f"Timeout loading BCTC page for {stock_symbol}")

            # Parse page source
            soup = BeautifulSoup(driver.page_source, features="html.parser")
            elements = soup.select('a.text-link')
            pattern = rf"{year}.*NAM"  # Pattern for BCTC: year followed by NAM

            for element in elements:
                href = element.get('href')
                if href and re.search(pattern, href, re.IGNORECASE):
                    links_to_download.append(href)
                    bctc_found = True
                    logger.debug(f"Found BCTC link: {href}")

            # --- Crawl BCTN (doctype=2) ---
            bctn_url = f"https://finance.vietstock.vn//{stock_symbol}/tai-tai-lieu.htm?doctype=2"
            logger.debug(f"Fetching BCTN page: {bctn_url}")
            driver.get(bctn_url)

            try:
                wait = WebDriverWait(driver, config.selenium_timeout)
                wait.until(ec.presence_of_element_located((By.CLASS_NAME, "text-link")))
                logger.debug("BCTN page loaded successfully")
            except TimeoutException:
                logger.warning(f"Timeout loading BCTN page for {stock_symbol}")

            # Parse page source
            soup = BeautifulSoup(driver.page_source, features="html.parser")
            elements = soup.select('a.text-link')
            pattern = rf"{year}"  # Pattern for BCTN: just the year

            for element in elements:
                href = element.get('href')
                if href and re.search(pattern, href, re.IGNORECASE):
                    # Avoid duplicates (same link might appear for both doctypes)
                    if href not in links_to_download:
                        links_to_download.append(href)
                        bctn_found = True
                        logger.debug(f"Found BCTN link: {href}")

            # Update dataframe
            df.at[idx, bctc_col] = "yes" if bctc_found else ""
            df.at[idx, bctn_col] = "yes" if bctn_found else ""

        except Exception as e:
            logger.error(f"Error processing stock {stock_symbol}: {e}", exc_info=True)
            # Mark as failed? We'll leave empty for now
            df.at[idx, bctc_col] = "error"
            df.at[idx, bctn_col] = "error"
            continue

        # Download files
        if links_to_download:
            logger.info(f"Downloading {len(links_to_download)} files for {stock_symbol}")
            for link in links_to_download:
                try:
                    download_file(link, company_folder)
                except Exception as e:
                    logger.error(f"Failed to download {link}: {e}")
                    # Continue with other links
        else:
            logger.warning(f"No reports found for {stock_symbol} in year {year}")

    # Close WebDriver
    if driver:
        logger.info("Closing WebDriver")
        driver.quit()

    # Save results
    try:
        df.to_excel(result_path, index=False)
        logger.info(f"Results saved to {result_path}")
    except Exception as e:
        logger.error(f"Failed to save results: {e}")
        return False, f"Failed to save results: {e}"

    success_msg = f"Successfully processed {total_stocks} stocks. Results saved to {result_path}"
    logger.info(success_msg)
    return True, success_msg


def download_file(url: str, folder: str, max_age_hours: int = 24) -> None:
    """
    Download a file from a URL to the specified folder.

    Args:
        url: URL of the file to download.
        folder: Directory to save the file.
        max_age_hours: Maximum age in hours to consider a file fresh (default: 24 hours).
    """
    # Extract filename from URL
    filename = os.path.basename(url)
    # Remove query parameters if present
    filename = filename.split('?')[0]
    # Sanitize filename
    filename = sanitize_filename(filename)
    if not filename:
        logger.warning(f"Could not determine filename from URL: {url}")
        return

    filepath = os.path.join(folder, filename)

    # Check if file exists and is not too old
    if os.path.exists(filepath):
        file_age_hours = (time.time() - os.path.getmtime(filepath)) / 3600
        if file_age_hours < max_age_hours:
            logger.debug(f"File exists and is fresh ({file_age_hours:.1f}h old), skipping: {filepath}")
            return
        else:
            logger.debug(f"File exists but is stale ({file_age_hours:.1f}h old), re-downloading: {filepath}")

    logger.debug(f"Downloading {url} to {filepath}")
    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()

        total_size = int(response.headers.get('content-length', 0))
        block_size = 1024 * 100  # 100KB

        with open(filepath, 'wb') as f, tqdm(
            desc=filename,
            total=total_size,
            unit='iB',
            unit_scale=True,
            unit_divisor=1024,
        ) as bar:
            for data in response.iter_content(block_size):
                size = f.write(data)
                bar.update(size)

        logger.debug(f"Download completed: {filepath}")

    except requests.RequestException as e:
        logger.error(f"Failed to download {url}: {e}")
        # Remove partial file if any
        if os.path.exists(filepath):
            os.remove(filepath)
        # Don't re-raise the exception - just log and continue


# For backward compatibility, provide a function that mimics the original script's behavior
def run_original_style(
    path: str = None,
    file: str = None,
    year: str = None
) -> None:
    """
    Run the crawler in a style similar to the original vietstock.py script.
    This function is provided for backward compatibility.

    Args:
        path: Path to folder containing the Excel file. If None, uses default.
        file: Name of the Excel file. If None, uses default.
        year: Year to filter reports. If None, uses default.
    """
    # Defaults matching the original script
    default_path = "/content/drive/MyDrive/repository"
    default_file = "stock_list.xlsx"
    default_year = "2021"

    path = path or default_path
    file = file or default_file
    year = year or default_year

    excel_path = os.path.join(path, file)
    output_folder = path  # Save company folders in the same path

    success, message = crawl_financial_reports(
        excel_path=excel_path,
        output_folder=output_folder,
        year=year
    )

    if success:
        print(message)
    else:
        print(f"Error: {message}")


# When module is run directly, execute the CLI
if __name__ == "__main__":
    # This block is actually handled by __main__.py, but we keep it for safety
    from .__main__ import main
    main()