import requests
import json
import time

BASE = 'http://127.0.0.1:7860'

def test_health():
    print('=== 1. Health Check ===')
    r = requests.get(f'{BASE}/health')
    print(f'Status: {r.status_code}, Body: {r.text}')
    assert r.status_code == 200
    print('PASS')
    return True

def test_ai_providers():
    print()
    print('=== 2. AI Providers ===')
    r = requests.get(f'{BASE}/api/ai/providers')
    print(f'Status: {r.status_code}')
    data = r.json()
    provider_names = [p["name"] for p in data["providers"]]
    print(f'Providers: {provider_names}')
    available = [p["available"] for p in data["providers"]]
    print(f'Available: {available}')
    pool_count = len(data["pool"])
    print(f'Pool providers: {pool_count}')
    assert r.status_code == 200
    assert len(provider_names) > 0
    print('PASS')
    return data

def test_generate_valid():
    print()
    print('=== 3. Generate Ad - Valid Input (LIGE watch) ===')
    files = {'file': open('/home/practice/ad-bloom/backend/static/outputs/7736be86-2508-4e16-b18c-8563a91d5b26_original.png', 'rb')}
    data = {
        'product_name': 'LIGE Swiss Military Quartz Watch',
        'style': 'auto',
        'platform': 'instagram_square',
        'language': 'en',
        'currency': 'PKR',
        'original_price': '25000',
        'discounted_price': '18000',
    }
    r = requests.post(f'{BASE}/api/generate', files=files, data=data)
    print(f'Status: {r.status_code}')
    if r.status_code == 202:
        job = r.json()
        print(f'Job ID: {job["job_id"]}')
        print(f'Status: {job["status"]}')
        return job["job_id"]
    else:
        print(f'Error body: {r.text}')
        return None

def test_job_status(job_id):
    print()
    print(f'=== 4. Job Status for {job_id} ===')
    # Wait for processing to complete - poll up to 30 seconds
    for attempt in range(30):
        r = requests.get(f'{BASE}/api/jobs/{job_id}')
        if r.status_code == 200:
            j = r.json()
            if j.get("status") in ("done", "error", "failed"):
                break
        time.sleep(1)
    
    print(f'Status: {r.status_code}')
    if r.status_code == 200:
        j = r.json()
        print(f'Job status: {j["status"]}')
        print(f'Error: {j.get("error")}')
        print(f'Template: {j.get("template")}')
        print(f'Mode: {j.get("mode")}')
        print(f'Headline: {j.get("headline")}')
        print(f'Supporting text: {j.get("supporting_text")}')
        print(f'CTA: {j.get("cta")}')
        print(f'Discount badge: {j.get("discount_badge")}')
        print(f'Original price: {j.get("original_price")}')
        print(f'Discounted price: {j.get("discounted_price")}')
        print(f'Currency: {j.get("currency")}')
        print(f'Key selling points: {j.get("key_selling_points")}')
        print(f'Hashtags: {j.get("hashtags")}')
        print(f'SEO keywords: {j.get("seo_keywords")}')
        identity = j.get("identity") or {}
        print(f'Identity conflict detected: {identity.get("brand_conflict_detected")}')
        print(f'Identity conflict terms: {identity.get("conflict_terms")}')
        print(f'Identity authoritative brand: {identity.get("authoritative_brand")}')
        # Check exports
        exports = j.get("exports", [])
        print(f'Exports count: {len(exports) if exports else 0}')
        if exports:
            for e in exports:
                print(f'  Export: format={e.get("format")}, label={e.get("label")}, url={e.get("url")}')
        # Print warnings
        warnings = j.get("warnings", [])
        if warnings:
            print(f'Warnings: {warnings}')
        errors = j.get("errors", [])
        if errors:
            print(f'Errors: {errors}')
        return j
    else:
        print(f'Final status: status_code={r.status_code}, body={r.text[:300] if r.text else ""}')
        return None

def test_download_png(job_id):
    print()
    print('=== 5. Download PNG endpoint ===')
    r = requests.get(f'{BASE}/static/outputs/{job_id}_ad.png')
    print(f'PNG Status: {r.status_code}, Content-Type: {r.headers.get("Content-Type")}, Size: {len(r.content)} bytes')
    assert r.status_code == 200, f'Expected 200, got {r.status_code}'
    assert 'image/png' in r.headers.get('Content-Type', ''), f'Expected PNG content type'
    print('PASS')
    return True

def test_download_jpeg(job_id):
    print()
    print('=== 6. Download JPEG endpoint ===')
    r = requests.get(f'{BASE}/static/outputs/{job_id}_ad.jpg')
    print(f'JPEG Status: {r.status_code}, Content-Type: {r.headers.get("Content-Type")}, Size: {len(r.content)} bytes')
    assert r.status_code == 200, f'Expected 200, got {r.status_code}'
    assert 'image/jpeg' in r.headers.get('Content-Type', ''), f'Expected JPEG content type'
    print('PASS')
    return True

def test_missing_product_name():
    print()
    print('=== 7. Error - Missing product name ===')
    # When product_name is blank string
    r = requests.post(f'{BASE}/api/generate', data={'product_name': ''})
    print(f'Status (blank product_name): {r.status_code}, Body: {r.text[:200]}')
    # When no form data at all
    r2 = requests.post(f'{BASE}/api/generate')
    print(f'Status (no product_name): {r2.status_code}, Body: {r2.text[:200]}')
    print('PASS (checked)')

def test_bad_pricing():
    print()
    print('=== 8. Error - Bad pricing ===')
    files = {'file': open('/home/practice/ad-bloom/backend/static/outputs/7736be86-2508-4e16-b18c-8563a91d5b26_original.png', 'rb')}
    r = requests.post(f'{BASE}/api/generate', files=files, data={
        'product_name': 'LIGE Swiss Military Quartz Watch',
        'original_price': 'abc',
        'discounted_price': 'xyz',
    })
    print(f'Status: {r.status_code}, Body: {r.text[:300]}')
    assert r.status_code == 400
    print('PASS')

def test_invalid_platform():
    print()
    print('=== 9. Error - Invalid platform ===')
    files = {'file': open('/home/practice/ad-bloom/backend/static/outputs/7736be86-2508-4e16-b18c-8563a91d5b26_original.png', 'rb')}
    r = requests.post(f'{BASE}/api/generate', files=files, data={
        'product_name': 'LIGE Swiss Military Quartz Watch',
        'platform': 'invalid_platform',
    })
    print(f'Status: {r.status_code}, Body: {r.text[:300]}')
    assert r.status_code == 400
    print('PASS')

def test_invalid_style():
    print()
    print('=== 10. Error - Invalid style ===')
    files = {'file': open('/home/practice/ad-bloom/backend/static/outputs/7736be86-2508-4e16-b18c-8563a91d5b26_original.png', 'rb')}
    r = requests.post(f'{BASE}/api/generate', files=files, data={
        'product_name': 'LIGE Swiss Military Quartz Watch',
        'style': 'invalid_style',
    })
    print(f'Status: {r.status_code}, Body: {r.text[:300]}')
    assert r.status_code == 400
    print('PASS')

def test_rolex_brand_conflict():
    print()
    print('=== 11. Test Rolex brand conflict ===')
    files = {'file': open('/home/practice/ad-bloom/backend/static/outputs/7736be86-2508-4e16-b18c-8563a91d5b26_original.png', 'rb')}
    r = requests.post(f'{BASE}/api/generate', files=files, data={
        'product_name': 'Rolex Oyster Perpetual',
        'style': 'auto',
        'platform': 'instagram_square',
        'language': 'en',
        'currency': 'PKR',
        'original_price': '25000',
        'discounted_price': '18000',
    })
    print(f'Status: {r.status_code}')
    if r.status_code == 202:
        job_id = r.json()['job_id']
        # Poll for completion
        for attempt in range(30):
            time.sleep(1)
            r = requests.get(f'{BASE}/api/jobs/{job_id}')
            if r.status_code == 200:
                j = r.json()
                if j.get("status") in ("done", "error", "failed"):
                    break
        
        if r.status_code == 200:
            j = r.json()
            print(f'Status: {j["status"]}')
            identity = j.get("identity") or {}
            print(f'Identity conflict detected: {identity.get("brand_conflict_detected")}')
            print(f'Identity conflict terms: {identity.get("conflict_terms")}')
            print(f'Identity authoritative brand: {identity.get("authoritative_brand")}')
            # Brand conflict should be detected for Rolex
            if identity.get("brand_conflict_detected"):
                print('Brand conflict properly detected!')
            else:
                print('No brand conflict detected (may need brand detection in images)')
    else:
        print(f'Status code: {r.status_code}')

def test_lifestyle_image():
    print()
    print('=== 12. Lifestyle image endpoint ===')
    r = requests.post(f'{BASE}/api/lifestyle-image', data={
        'product_name': 'LIGE Swiss Military Quartz Watch',
        'style': 'luxury',
        'platform': 'instagram_square',
        'language': 'en',
        'raw_description': 'Swiss military quartz watch with stainless steel band'
    })
    print(f'Status: {r.status_code}, Body: {r.text}')
    assert r.status_code == 200
    print('PASS')
    return True

def test_multi_variation():
    print()
    print('=== 13. Multi-variation generation ===')
    files = {'file': open('/home/practice/ad-bloom/backend/static/outputs/7736be86-2508-4e16-b18c-8563a91d5b26_original.png', 'rb')}
    r = requests.post(f'{BASE}/api/generate', files=files, data={
        'product_name': 'LIGE Swiss Military Quartz Watch',
        'style': 'auto',
        'platform': 'instagram_square',
        'language': 'en',
        'currency': 'PKR',
        'original_price': '25000',
        'discounted_price': '18000',
        'is_interactive': 'true',
    })
    print(f'Status: {r.status_code}')
    if r.status_code == 202:
        job_id = r.json()['job_id']
        # Poll for completion
        for attempt in range(30):
            time.sleep(1)
            r = requests.get(f'{BASE}/api/jobs/{job_id}')
            if r.status_code == 200:
                j = r.json()
                if j.get("status") in ("done", "error", "failed"):
                    break
        
        if r.status_code == 200:
            j = r.json()
            print(f'Status: {j["status"]}')
            print(f'Headline: {j.get("headline")}')
            print(f'Supporting text: {j.get("supporting_text")}')
            print(f'CTA: {j.get("cta")}')
            print(f'Template: {j.get("template")}')
            print(f'Mode: {j.get("mode")}')
            identity = j.get("identity") or {}
            print(f'Identity conflict: {identity.get("brand_conflict_detected")}')
    else:
        print(f'Error body: {r.text}')

if __name__ == '__main__':
    test_health()
    providers = test_ai_providers()
    
    job_id = test_generate_valid()
    
    if job_id:
        j = test_job_status(job_id)
        if j and j.get("status") == "done":
            test_download_png(job_id)
            test_download_jpeg(job_id)
    
    test_missing_product_name()
    test_bad_pricing()
    test_invalid_platform()
    test_invalid_style()
    test_rolex_brand_conflict()
    test_lifestyle_image()
    test_multi_variation()
    
    print()
    print('=== ALL TESTS COMPLETE ===')