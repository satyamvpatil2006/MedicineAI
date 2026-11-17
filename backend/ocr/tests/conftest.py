def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "slow: tests that run real OCR (need Tesseract)"
    )