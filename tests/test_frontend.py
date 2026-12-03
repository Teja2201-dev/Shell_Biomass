import json
import os
import re
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_ROOT = os.path.join(PROJECT_ROOT, "02_BACKEND")
for _path in (BACKEND_ROOT, PROJECT_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

os.environ['MPLCONFIGDIR'] = os.path.join(PROJECT_ROOT, '.matplotlib_cache')

from backend.app import app


def run_frontend_tests():
    print("=" * 60)
    print("RUNNING FRONTEND MODULARIZATION & ASSET VERIFICATION SUITE")
    print("=" * 60)

    client = app.test_client()
    all_passed = True

    def check(condition, msg):
        nonlocal all_passed
        if condition:
            print(f" [PASS] {msg}")
        else:
            print(f" [FAIL] {msg}")
            all_passed = False

    # 1. Static CSS and JS assets load cleanly
    expected_assets = [
        '/static/css/design-system.css',
        '/static/css/tokens-compat.css',
        '/static/css/pages/home.css',
        '/static/css/pages/predict.css',
        '/static/css/pages/marketplace.css',
        '/static/css/pages/historical.css',
        '/static/css/pages/database.css',
        '/static/css/pages/xai.css',
        '/static/js/main.js',
        '/static/js/pages/home.js',
        '/static/js/pages/predict.js',
        '/static/js/pages/marketplace.js',
        '/static/js/pages/historical.js',
        '/static/js/pages/database.js',
    ]
    for asset in expected_assets:
        resp = client.get(asset)
        check(resp.status_code == 200 and len(resp.data) > 0, f"Static asset {asset} -> {resp.status_code} ({len(resp.data)} bytes)")

    # 2. Verify each page renders shared components + page-specific CSS/JS + no raw Jinja errors
    page_expectations = [
        ('/', 200, ['/static/css/pages/home.css', '/static/js/pages/home.js', 'siteHeader', 'mobileNavDrawer', 'siteFooter']),
        ('/predict', 200, ['/static/css/pages/predict.css', '/static/js/pages/predict.js', 'predictForm']),
        ('/marketplace', 200, ['/static/css/pages/marketplace.css', '/static/js/pages/marketplace.js', 'marketplace-data']),
        ('/historical', 200, ['/static/css/pages/historical.css', '/static/js/pages/historical.js', 'recordsTable']),
        ('/database', 200, ['/static/css/pages/database.css', '/static/js/pages/database.js', 'dbLimitSelect']),
        ('/comparison', 200, ['/static/css/design-system.css', '/static/js/main.js', '/outputs/model_comparison_metrics.png']),
        ('/xai', 200, ['/static/css/pages/xai.css', '/outputs/xai_global_feature_importance.png']),
        ('/missing-page-check', 404, ['/static/css/design-system.css', '/static/js/main.js', 'Agricultural Field Record Not Found']),
    ]

    for route, status, markers in page_expectations:
        resp = client.get(route)
        html = resp.data.decode('utf-8', errors='ignore')
        missing = [m for m in markers if m not in html]
        check(resp.status_code == status and not missing, f"GET {route} -> {resp.status_code}, markers ok (missing={missing})")
        check('{{' not in html and '{%' not in html, f"GET {route} has no unrendered Jinja syntax")

    # 3. Verify marketplace JSON context deserializes cleanly & no inline handlers remain
    mk_html = client.get('/marketplace?district=Ananthapur&biomass_tonnes=100').data.decode('utf-8')
    match = re.search(r'<script id="marketplace-data" type="application/json">\s*(.*?)\s*</script>', mk_html, re.S)
    check(match is not None, "Marketplace page contains #marketplace-data JSON block")
    if match:
        parsed = json.loads(match.group(1))
        check(
            isinstance(parsed.get('matchedFactories'), list)
            and len(parsed['matchedFactories']) > 0
            and parsed.get('originDistrict') == 'Ananthapur'
            and bool(parsed.get('selectedFactoryId')),
            f"Marketplace JSON deserializes cleanly ({len(parsed.get('matchedFactories', []))} matched factories)"
        )
    mk_main_match = re.search(r'<main\b[^>]*>(.*?)</main>', mk_html, re.S)
    mk_main_html = mk_main_match.group(1) if mk_main_match else mk_html
    check(
        not re.search(r'\bon(click|change|input|submit|keydown|keyup)\s*=', mk_main_html, re.I),
        "Marketplace <main> content contains zero inline on* event-handler attributes"
    )
    check('id="confirmTermSheetBtn"' in mk_html and 'id="confirmTermSheetLabel"' in mk_html, "Marketplace confirmation button hooks present")

    # 4. Verify interactive POST submissions across predict, xai, historical, and database query
    r_pred = client.post('/predict', data={'place': 'Kadapa YSR', 'area': '40', 'unit': 'hectares', 'soil_condition': 'irrigated', 'weather_condition': 'abundant', 'model': 'hybrid'})
    check(r_pred.status_code == 200 and 'Simulated Groundnut Shell Biomass Forecast' in r_pred.data.decode('utf-8'), "POST /predict computes forecast")

    r_xai = client.post('/xai', data={'district': 'Chittoor', 'year': '2016'})
    check(r_xai.status_code == 200 and 'Chittoor (2016)' in r_xai.data.decode('utf-8'), "POST /xai renders local SHAP explanation")

    r_hist = client.post('/historical', data={'district': 'Kurnool', 'year': '2025', 'model': 'hybrid'})
    check(r_hist.status_code == 200 and 'Kurnool' in r_hist.data.decode('utf-8'), "POST /historical evaluates custom year 2025")

    r_db = client.get('/database?table=industrial_off_takers&limit=25')
    check(r_db.status_code == 200 and 'industrial_off_takers' in r_db.data.decode('utf-8'), "GET /database switches table and row limit")

    print("=" * 60)
    if all_passed:
        print("ALL FRONTEND TESTS PASSED SUCCESSFULLY!")
    else:
        print("SOME FRONTEND TESTS FAILED!")
    print("=" * 60)
    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(run_frontend_tests())
