from neo4j import GraphDatabase
import json
import os

# ===== NEO4J AYARLARI =====
URI = "bolt://localhost:7687"
USER = "neo4j"
PASSWORD = "film2026"   # KENDİ NEO4J ŞİFREN

driver = None
selected_movie = None


# ===== BAĞLANTI =====
def connect():
    global driver
    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
        driver.verify_connectivity()
        print("Neo4j bağlantısı başarılı.")
        return True
    except Exception:
        print("Neo4j bağlantısı kurulamadı.")
        return False


# ===== 1. FILM ARA =====
def film_ara():
    global selected_movie

    kelime = input("Aranacak film adı: ").strip()
    if not kelime:
        print("Boş arama yapılamaz.")
        return

    query = """
    MATCH (m:Movie)
    WHERE toLower(m.title) CONTAINS toLower($q)
    RETURN m.title AS title, m.released AS year
    ORDER BY year
    """

    with driver.session() as session:
        results = list(session.run(query, q=kelime))

    if not results:
        print("Sonuç bulunamadı.")
        return

    for i, r in enumerate(results, 1):
        print(f"{i}) {r['title']} ({r['year']})")

    while True:
        try:
            secim = int(input("Film seç (numara): "))
            if secim < 1 or secim > len(results):
                print("Geçersiz numara, tekrar deneyin.")
                continue
            selected_movie = results[secim - 1]["title"]
            print("Seçilen film:", selected_movie)
            break
        except:
            print("Lütfen sayı giriniz.")


# ===== 2. FILM DETAY =====
def film_detay():
    if not selected_movie:
        print("Önce film arayıp seçmelisiniz.")
        return

    query = """
    MATCH (m:Movie {title:$title})
    OPTIONAL MATCH (d:Person)-[:DIRECTED]->(m)
    OPTIONAL MATCH (a:Person)-[:ACTED_IN]->(m)
    RETURN m.title AS title,
           m.released AS year,
           m.tagline AS tagline,
           collect(DISTINCT d.name) AS directors,
           collect(DISTINCT a.name) AS actors
    """

    with driver.session() as session:
        r = session.run(query, title=selected_movie).single()

    print("\n--- Film Detayı ---")
    print("Ad:", r["title"])
    print("Yıl:", r["year"])
    print("Tagline:", r["tagline"] if r["tagline"] else "Yok")
    print("Yönetmenler:", ", ".join(r["directors"]) if r["directors"] else "Yok")

    if r["actors"]:
        print("Oyuncular:", ", ".join(r["actors"][:5]))
    else:
        print("Oyuncular: Yok")


# ===== 3. GRAPH.JSON (GÜNCELLENDİ) =====
def graph_json():
    if not selected_movie:
        print("Önce film seçmelisiniz.")
        return

    query = """
    MATCH (m:Movie {title:$title})
    OPTIONAL MATCH (p:Person)-[r]->(m)
    RETURN m.title AS movie,
           p.name AS person,
           type(r) AS rel
    """

    with driver.session() as session:
        data = list(session.run(query, title=selected_movie))

    nodes = [{"id": selected_movie, "label": "Movie"}]
    links = []

    persons = set()

    for r in data:
        if r["person"]:
            if r["person"] not in persons:
                nodes.append({"id": r["person"], "label": "Person"})
                persons.add(r["person"])

            links.append({
                "source": r["person"],
                "target": selected_movie,
                "type": r["rel"]
            })

    # Klasörü oluştur
    os.makedirs("exports", exist_ok=True)
    
    # Dosya yolunu belirle
    dosya_yolu = os.path.join("exports", "graph.json")
    
    with open(dosya_yolu, "w", encoding="utf-8") as f:
        json.dump(
            {"nodes": nodes, "links": links},
            f,
            indent=2,
            ensure_ascii=False
        )

    # Dosyanın tam bilgisayar adresini ekrana yazdırır
    print(f"\ngraph.json oluşturuldu!")
    print(f"DOSYA KONUMU: {os.path.abspath(dosya_yolu)}")


# ===== ANA MENU =====
def main():
    if not connect():
        return

    while True:
        print("\n--- MovieGraphPy ---")
        print("1. Film Ara")
        print("2. Film Detayı Göster")
        print("3. Seçili Film için graph.json Oluştur")
        print("4. Çıkış")

        secim = input("Seçim: ").strip()

        if secim == "1":
            film_ara()
        elif secim == "2":
            film_detay()
        elif secim == "3":
            graph_json()
        elif secim == "4":
            break
        else:
            print("Geçersiz seçim.")

    driver.close()


if __name__ == "__main__":
    main()