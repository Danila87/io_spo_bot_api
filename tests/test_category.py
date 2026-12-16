from main_test import client

def test_get_categories_all():
    response = client.get("/songs/categories/")
    assert response.status_code == 200

def test_get_categories_by_ids():
    response = client.get("/songs/categories/", params={"category_ids": [1, 2]})
    assert response.status_code == 200

def test_insert_category():
    payload = [
        {
            "name": "Тестовая категория"
        }
    ]
    response = client.post("/songs/categories/", json=payload)

    data = response.json()

    assert response.status_code == 200
    assert data["data"]
