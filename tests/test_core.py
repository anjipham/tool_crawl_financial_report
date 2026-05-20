"""Test module for core crawling functionality."""
import os
import sys
import tempfile
import pandas as pd
import requests
from unittest.mock import Mock, patch

# Add the crawler package to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from crawler.core import crawl_financial_reports, download_file


def test_download_file_success():
    """Test successful file download."""
    with tempfile.TemporaryDirectory() as tmpdir:
        url = "http://example.com/test.pdf"
        # Mock requests.get
        with patch('crawler.core.requests.get') as mock_get:
            # Setup mock response
            mock_response = Mock()
            mock_response.headers = {'content-length': '100'}
            mock_response.iter_content.return_value = [b'test' * 25]  # 100 bytes
            mock_response.raise_for_status.return_value = None
            mock_get.return_value = mock_response

            # Call download_file
            download_file(url, tmpdir)

            # Verify file was created
            expected_path = os.path.join(tmpdir, 'test.pdf')
            assert os.path.exists(expected_path)
            # Verify content
            with open(expected_path, 'rb') as f:
                assert f.read() == b'test' * 25

def test_download_file_skip_existing():
    """Test that existing files are skipped."""
    with tempfile.TemporaryDirectory() as tmpdir:
        url = "http://example.com/test.pdf"
        expected_path = os.path.join(tmpdir, 'test.pdf')
        # Create existing file
        with open(expected_path, 'w') as f:
            f.write('existing')

        with patch('crawler.core.requests.get') as mock_get:
            download_file(url, tmpdir)
            # Should not have called requests.get
            mock_get.assert_not_called()

def test_download_file_http_error():
    """Test handling of HTTP errors."""
    with tempfile.TemporaryDirectory() as tmpdir:
        url = "http://example.com/test.pdf"
        with patch('crawler.core.requests.get') as mock_get:
            mock_get.side_effect = requests.RequestException("HTTP Error")
            # Should not raise exception (handled in function)
            download_file(url, tmpdir)
            # Function logs error but doesn't propagate

def test_crawl_financial_reports_success(mocker):
    """Test successful crawl with mocked dependencies."""
    # Setup test data
    test_df = pd.DataFrame({
        'Mã CK Stockbiz + Vietstock': ['VIC', 'VHM'],
        'Mã công ty': ['VIC', 'VHM']
    })
    mocker.patch('crawler.core.pd.read_excel', return_value=test_df)

    # Setup mock webdriver and elements
    mock_driver = Mock()
    mocker.patch('crawler.core.webdriver.Chrome', return_value=mock_driver)
    mock_driver.page_source = "<html><body></body></html>"

    # Setup mock WebDriverWait
    mock_wait_instance = Mock()
    mocker.patch('crawler.core.WebDriverWait', return_value=mock_wait_instance)
    mock_wait_instance.until.return_value = Mock()

    # Setup mock BeautifulSoup to return links
    mock_soup = Mock()
    mocker.patch('crawler.core.BeautifulSoup', return_value=mock_soup)
    # For BCTC page (doctype=1)
    mock_soup.select.return_value = [
        Mock(get=Mock(return_value="http://example.com/vic_2023_nam.pdf")),
        Mock(get=Mock(return_value="http://example.com/vic_2023_nam2.pdf"))
    ]
    # For BCTN page (doctype=2) - we'll reset for second call
    mock_soup.select.side_effect = [
        [Mock(get=Mock(return_value="http://example.com/vic_2023_nam.pdf"))],  # BCTC
        [Mock(get=Mock(return_value="http://example.com/vic_2023.pdf"))],      # BCTN
        [Mock(get=Mock(return_value="http://example.com/vhm_2023_nam.pdf"))],  # BCTC for VHM
        [Mock(get=Mock(return_value="http://example.com/vhm_2023.pdf"))]       # BCTN for VHM
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        success, message = crawl_financial_reports(
            excel_path="dummy.xlsx",
            output_folder=tmpdir,
            year="2023"
        )

        assert success == True
        assert "Successfully processed" in message
        # Verify driver was quit
        mock_driver.quit.assert_called_once()


def test_crawl_financial_reports_read_error(mocker):
    """Test handling of Excel read errors."""
    mocker.patch('crawler.core.pd.read_excel', side_effect=Exception("Failed to read Excel"))

    success, message = crawl_financial_reports(excel_path="dummy.xlsx")
    assert success == False
    assert "Failed to read Excel file" in message


def test_crawl_financial_reports_webdriver_error(mocker):
    """Test handling of WebDriver initialization errors."""
    mocker.patch('crawler.core.pd.read_excel', return_value=pd.DataFrame({
        'Mã CK Stockbiz + Vietstock': ['VIC'],
        'Mã công ty': ['VIC']
    }))
    mocker.patch('crawler.core.webdriver.Chrome', side_effect=Exception("Failed to create driver"))

    success, message = crawl_financial_reports(excel_path="dummy.xlsx")
    assert success == False
    assert "Failed to initialize WebDriver" in message