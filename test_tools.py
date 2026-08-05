from tools import search_web, fetch_page

print("Testing search_web...")
print("-" * 80)

search_results = search_web("Pinecone vector database pricing")
print(search_results)

print("\n\nTesting fetch_page...")
print("-" * 80)

page_text = fetch_page("https://www.pinecone.io/pricing/")
print(page_text[:1500])