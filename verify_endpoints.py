import requests
import time

BASE_URL = "http://127.0.0.1:5000"

def test_endpoint(session, method, url, data=None):
    try:
        full_url = f"{BASE_URL}{url}"
        if method == 'GET':
            response = session.get(full_url)
        elif method == 'POST':
            response = session.post(full_url, data=data)
        else:
            print(f"Skipping {method} {url}")
            return
            
        print(f"[{method}] {url}: {response.status_code}")
        if response.status_code >= 500:
            print(f"ERROR content: {response.text[:200]}")
        return response
        
    except Exception as e:
        print(f"[{method}] {url}: ERROR - {str(e)}")
        return None

def verify_all():
    session = requests.Session()
    
    print("--- Public Endpoints ---")
    test_endpoint(session, 'GET', '/')
    test_endpoint(session, 'GET', '/chcs')
    # Assuming CHC ID 1 exists from seed
    test_endpoint(session, 'GET', '/chc/1') 
    
    print("\n--- Login as Govt Admin ---")
    login_data = {'username': 'govt_admin', 'password': 'admin123'}
    start_time = time.time()
    resp = test_endpoint(session, 'POST', '/login', data=login_data)
    if resp and resp.url.endswith('/admin/dashboard'):
        print("Login Successful")
    else:
        print("Login Failed")
        # return # Continue to see what else fails

    print("\n--- Govt Admin Endpoints ---")
    admin_endpoints = [
        '/admin/dashboard',
        '/admin/analytics',
        '/admin/analytics/regional',
        '/admin/analytics/machines',
        '/admin/chcs',
        '/admin/chc/1'
    ]
    for url in admin_endpoints:
        test_endpoint(session, 'GET', url)

    print("\n--- API Endpoints (as Govt Admin) ---")
    api_endpoints = [
        '/api/stats/summary',
        '/api/state/Haryana/districts',
        '/api/usage/trend',
        '/api/crop/distribution'
    ]
    for url in api_endpoints:
        test_endpoint(session, 'GET', url)

    print("\n--- Logout ---")
    test_endpoint(session, 'GET', '/logout')

    print("\n--- Login as CHC Admin ---")
    # Username format from seed_data: admin_{district_lower}
    # Seed data has 'Karnal Agro Solutions' -> Karnal -> admin_karnal
    login_data = {'username': 'admin_karnal', 'password': 'password123'}
    resp = test_endpoint(session, 'POST', '/login', data=login_data)
    if resp and resp.url.endswith('/chc/dashboard'):
        print("Login Successful")
    else:
        print("Login Failed")

    print("\n--- CHC Admin Endpoints ---")
    chc_endpoints = [
        '/chc/dashboard',
        '/chc/machines',
        '/chc/machines/add', # GET
        '/chc/bookings',
        '/chc/bookings/create', # GET
        '/chc/usage/history',
        '/chc/reports'
    ]
    for url in chc_endpoints:
        test_endpoint(session, 'GET', url)

    print("\n--- API Endpoints (as CHC Admin) ---")
    # CHC ID 1 corresponds to Karnal likely (first in list)
    api_chc_endpoints = [
        '/api/chc/1/machines',
        '/api/chc/1/stats'
    ]
    for url in api_chc_endpoints:
        test_endpoint(session, 'GET', url)

if __name__ == "__main__":
    verify_all()
