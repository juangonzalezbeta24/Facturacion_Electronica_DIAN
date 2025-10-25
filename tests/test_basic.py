# CREAR tests/test_basic.py:

import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_generate_invoice_invalid_data():
    response = client.post("/generar-factura/", json={})
    assert response.status_code == 400

def test_validate_endpoint():
    sample_data = {
        "invoice_number": "TEST-001",
        "issue_date": "2024-01-15",
        "issue_time": "14:30:00",
        "invoice_type": "01",
        "supplier": {
            "nit": "900123456-7",
            "legal_name": "Empresa SAS",
            "commercial_name": "Empresa SAS",
            "department": "Bogotá",
            "department_code": "11",
            "city": "Bogotá",
            "city_code": "11001",
            "address": "Calle 123 # 45-67",
            "tax_scheme_id": "01",
            "tax_scheme_name": "IVA",
            "tax_type_code": "01",
            "responsibility_code": "O-13"
        },
        "customer": {
            "nit": "800987654-3",
            "legal_name": "Cliente SAS",
            "commercial_name": "Cliente SAS"
        },
        "items": [
            {
                "description": "Producto de prueba",
                "quantity": 2,
                "price": 50000,
                "unit_code": "C62"
            }
        ],
        "software_security_code": "123456"
    }
    
    response = client.post("/validar-datos/", json=sample_data)
    assert response.status_code == 200