from main_test import client

def test_get_songs_all():
    response = client.get("/songs")
    assert response.status_code == 200

def test_get_songs_one():
    response = client.get("/songs", params={"song_id": [1]})
    assert response.status_code == 200

def test_get_songs_by_category():
    response = client.get("/songssadasd", params={"category_id": 1})
    assert response.status_code == 200

def test_insert_song():
    payload = [
  {
    "category": 1,
    "file_path": "/path/to/file.mp3",
    "text": "А мы не ангелы парень, нет мы не ангелы",
    "title": "Ангел свепппппта",
    "title_search": "ангелсвета"
  }
]

    response = client.post("/songs", json=payload)
    assert response.status_code in (200, 400)