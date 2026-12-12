def pytest_configure(config):
    config.addinivalue_line("markers", "static: no network")
    config.addinivalue_line("markers", "live: hits live services")
