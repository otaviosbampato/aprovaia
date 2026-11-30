def test_cors_allows_configured_origin(client):
    response = client.options(
        "/health/live",
        headers={
            "Origin": "https://app.aprova.test",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://app.aprova.test"


def test_cors_rejects_unconfigured_origin(client):
    response = client.options(
        "/health/live",
        headers={
            "Origin": "https://malicious.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert "access-control-allow-origin" not in response.headers
