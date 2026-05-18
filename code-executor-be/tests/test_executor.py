from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_execute_python_success():
    response = client.post(
        "/execute",
        json={"language": "python", "code": "print('hello from python')"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "hello from python" in data["output"]

def test_execute_javascript_success():
    response = client.post(
        "/execute",
        json={"language": "javascript", "code": "console.log('hello from javascript')"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "hello from javascript" in data["output"]

def test_unsupported_language():
    response = client.post(
        "/execute",
        json={"language": "ruby", "code": "puts 'hello'"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "error"
    assert "Unsupported language" in data["output"]

def test_python_network_block():
    code = """
import socket
socket.socket(socket.AF_INET, socket.SOCK_STREAM)
"""
    response = client.post(
        "/execute",
        json={"language": "python", "code": code},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "error"
    assert "Network access is disabled" in data["output"]

def test_javascript_network_block():
    code = """
const my_net = require('net');
new my_net.Socket().connect(80, 'google.com');
"""
    response = client.post(
        "/execute",
        json={"language": "javascript", "code": code},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "error"
    assert "Network access via net.Socket is disabled" in data["output"]
