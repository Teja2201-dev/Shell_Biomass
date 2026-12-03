import sys
import os
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_ROOT = os.path.join(PROJECT_ROOT, "02_BACKEND")
for _path in (BACKEND_ROOT, PROJECT_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

os.environ['MPLCONFIGDIR'] = os.path.join(PROJECT_ROOT, '.matplotlib_cache')

from backend.app import app

def run_tests():
    print("=" * 60)
    print("RUNNING END-TO-END SUITE VIA TEST CLIENT")
    print("=" * 60)

    client = app.test_client()

    routes = [
        ('/', 'GET', 200, ['Groundnut Biomass AI', 'mac-dock-shelf', 'heroDistrictSearch', '↺ Reset']),
        ('/predict', 'GET', 200, ['Custom Farm Land Biomass Estimation', 'predictDistrictSearch', '↺ Reset']),
        ('/marketplace', 'GET', 200, ['Company-Specific Distance', 'factory-grid']),
        ('/comparison', 'GET', 200, ['Model Performance Comparison', 'table-responsive', 'VotingRegressor']),
        ('/xai', 'GET', 200, ['Explainable AI (XAI) via TreeSHAP', 'xai-global-grid', 'table-responsive']),
        ('/historical', 'GET', 200, ['Historical District Records', 'hist-query-form', 'hist-filter-grid']),
        ('/database', 'GET', 200, ['Relational Database Explorer', 'table-scroll-container']),
        ('/nonexistent_route_404_check', 'GET', 404, ['Agricultural Field Record Not Found', '404', 'Return to Home Dashboard']),
    ]

    all_passed = True
    for route, method, expected_status, expected_strings in routes:
        if method == 'GET':
            resp = client.get(route)
        else:
            resp = client.post(route)

        status_ok = (resp.status_code == expected_status)
        content_text = resp.data.decode('utf-8', errors='ignore')

        missing_strings = [s for s in expected_strings if s not in content_text]
        if status_ok and not missing_strings:
            print(f" [PASS] {method} {route} -> {resp.status_code}")
        else:
            print(f" [FAIL] {method} {route} -> Expected {expected_status}, got {resp.status_code}")
            if missing_strings:
                print(f"        Missing expected strings: {missing_strings}")
            all_passed = False

    # Test POST /predict (Future forecasting)
    print("\nTesting POST /predict (Future forecasting)...")
    post_predict = client.post('/predict', data={
        'place': 'Chittoor',
        'area': '45',
        'unit': 'acres',
        'model': 'hybrid',
        'soil_condition': 'normal',
        'weather_condition': 'normal'
    })
    if post_predict.status_code == 200 and 'Chittoor' in post_predict.data.decode('utf-8'):
        print(" [PASS] POST /predict -> 200 with forecast output rendered")
    else:
        print(f" [FAIL] POST /predict -> status {post_predict.status_code}")
        all_passed = False

    # Test custom 500 template rendering directly inside a Flask request context
    print("\nTesting custom 500 error page template...")
    with app.test_request_context('/'):
        from flask import render_template
        rendered_500 = render_template('500.html', active_page='500')
        if 'Calculation Engine Encountered an Error' in rendered_500 and '500' in rendered_500:
            print(" [PASS] 500.html renders correctly with agricultural error design")
        else:
            print(" [FAIL] 500.html content mismatch")
            all_passed = False

    print("=" * 60)
    if all_passed:
        print("ALL VERIFICATION TESTS PASSED SUCCESSFULLY!")
    else:
        print("SOME TESTS FAILED! Please check logs above.")
    print("=" * 60)
    return 0 if all_passed else 1

if __name__ == '__main__':
    sys.exit(run_tests())
