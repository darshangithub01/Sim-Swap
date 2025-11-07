
def test_jwks_endpoint(client):
    response = client.get("/.well-known/jwks.json")
    assert response.status_code == 200
    
    data = response.json()
    assert isinstance(data, dict)
    assert "keys" in data and isinstance(data["keys"], list)
    assert len(data["keys"]) > 0
    
    for key in data["keys"]:
        assert key.get("kty") == "RSA"
        assert isinstance(key.get("n"), str) and key["n"] != ""
        assert isinstance(key.get("e"), str) and key["e"] != ""
        
        assert "kid" in key and isinstance(key["kid"], str)
        assert "alg" in key and key["alg"].startswith("RS")
        assert key.get("use") in ("sig", "enc")
        