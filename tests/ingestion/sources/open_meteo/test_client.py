import pytest
import pandas as pd
import requests
from gridpulse_data_pipeline.ingestion.sources.open_meteo import client as client_module

def test_fetch_weather_data_returns_api_response(monkeypatch):
    """Verify that fetch_weather_data() successfully retrieves and returns API data"""

    # Define the API request parameter
    params = {
        "latitude": "50.0",
        "longitude": "8.0"
    }

    # Define the expected API response
    expected_response = [{
        "longitude": "50.0",
        "latitude": "8.0",
        "hourly":{
            "temperature_2m": [10.0]
        }
    }]

    class MockResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return expected_response

    # Simulate the HTTP GET request
    def mock_get(url, params, timeout):
        return MockResponse()

    # Replace the real HTTP GET request with our mock function
    monkeypatch.setattr(client_module.requests, "get", mock_get)

    # Execute the function being tested
    result = client_module.fetch_weather_data(params)

    # Verify that the function returns the expected API response
    assert result == expected_response

def test_fetch_weather_data_raises_http_error(monkeypatch):
    """Verify that fetch_weather_data() raises an HTTPError when the API request fails"""
    params = {
        "latitude": "50.0",
        "longitude": "8.0"
    }
    class MockErrorResponse:
        def raise_for_status(self):
            raise requests.HTTPError("Simulated API HTTP error")

    # Simulate an HTTP request that returns an error response
    def mock_get(url, params, timeout):
        return MockErrorResponse()

    # Replace the real HTTP GET request with our simulated error request
    monkeypatch.setattr(client_module.requests, "get", mock_get)

    # Verify that fetch_weather_data() raises the expected HTTP error
    with pytest.raises(requests.HTTPError):
        client_module.fetch_weather_data(params)

def test_fetch_weather_data_raises_connection_error(monkeypatch):
    """Verify that fetch_weather_data() raises a ConnectionError when the API is unreachable"""
    params = {
        "latitude": "50.0",
        "longitude": "8.0"
    }

    # Simulate a failed connection to the API
    def mock_get(url, params, timeout):
        raise requests.ConnectionError("Simulated API connection failure")

    # Replace the real HTTP GET request with our simulated connection failure
    monkeypatch.setattr(client_module.requests, "get", mock_get)

    # Verify that fetch_weather_data() raises the expected connection error
    with pytest.raises(requests.ConnectionError):
        client_module.fetch_weather_data(params)

def test_fetch_weather_data_raises_value_error_for_unexpected_response(monkeypatch):
    """Verify that fetch_weather_data() rejects an unexpected API response structure"""
    params = {
        "latitude": "50.0",
        "longitude": "8.0"
    }

    # Define an unexpected response
    unexpected_response = {
        "error": True,
        "reason": "Invalid request"
    }

    class MockResponse:
        def raise_for_status(self):
            pass
        def json(self):
            return unexpected_response

    # Simulate a successful HTTP request with an unexpected response structure
    def mock_get(url, params, timeout):
        return MockResponse()

    # Replace the real HTTP GET request with our mock function
    monkeypatch.setattr(client_module.requests, "get", mock_get)

    with pytest.raises(ValueError):
        client_module.fetch_weather_data(params)

def test_fetch_weather_data_raises_json_decode_error(monkeypatch):
    """Verify that fetch_weather_data() propagates JSON decoding errors when the API response contains invalid JSON"""

    params = {
        "latitude": "50.0",
        "longitude": "8.0"
    }
    class MockResponse:
        def raise_for_status(self):
            pass
        def json(self):
            raise requests.exceptions.JSONDecodeError("Invalid JSON", "invalid", 0)

    def mock_get(url, params, timeout):
        return MockResponse()

    monkeypatch.setattr(client_module.requests, "get", mock_get)
    with pytest.raises(requests.exceptions.JSONDecodeError):
        client_module.fetch_weather_data(params)

def test_build_weather_params_raises_value_error_for_empty_batch():
    """Verify that build_weather_params() raises a ValueError when given an empty DataFrame"""
    empty_dataframe = pd.DataFrame()
    with pytest.raises(ValueError):
        client_module.build_weather_params(empty_dataframe)