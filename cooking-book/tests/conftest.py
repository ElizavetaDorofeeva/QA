import pytest
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "http://127.0.0.1:8000"


@pytest.fixture(scope="session")
def http_session():
    session = requests.Session()
    retry = Retry(total=2, backoff_factor=0.1, status_forcelist=[500, 502, 503, 504])
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    yield session
    session.close()


@pytest.fixture(scope="function")
def api_client(http_session):
    class APIClient:
        def __init__(self, session, base_url):
            self.session = session
            self.base_url = base_url
        
        def _url(self, path):
            return f"{self.base_url}{path}"
        
        def get(self, path, **kwargs):
            return self.session.get(self._url(path), **kwargs)
        
        def post(self, path, json=None, **kwargs):
            return self.session.post(self._url(path), json=json, **kwargs)
        
        def put(self, path, json=None, **kwargs):
            return self.session.put(self._url(path), json=json, **kwargs)
        
        def delete(self, path, **kwargs):
            return self.session.delete(self._url(path), **kwargs)
    
    yield APIClient(http_session, BASE_URL)


@pytest.fixture(scope="function")
def cleanup_products(api_client):
    created_ids = []
    yield created_ids
    for prod_id in created_ids:
        try:
            api_client.delete(f"/products/{prod_id}")
        except:
            pass


@pytest.fixture(scope="function")
def cleanup_recipes(api_client):
    created_ids = []
    yield created_ids
    for rec_id in created_ids:
        try:
            api_client.delete(f"/recipes/{rec_id}")
        except:
            pass