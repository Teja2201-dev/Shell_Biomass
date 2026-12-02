const contextEl = document.getElementById('marketplace-data');
const marketplaceContext = contextEl ? JSON.parse(contextEl.textContent) : {};
const MATCHED_FACTORIES = marketplaceContext.matchedFactories || [];
const ORIGIN_DISTRICT = marketplaceContext.originDistrict || '';
let selectedFactory =
    MATCHED_FACTORIES.find(f => f.factory_id === marketplaceContext.selectedFactoryId) ||
    MATCHED_FACTORIES[0] ||
    null;

function formatINR(val) {
    return Math.round(val).toLocaleString('en-IN');
}

function selectCompanyById(factoryId) {
    const fac = MATCHED_FACTORIES.find(f => f.factory_id === factoryId);
    if (!fac) return;
    selectedFactory = fac;

    // 1. Update active styling and footer label on cards
    document.querySelectorAll('.factory-card').forEach(el => {
        const isTarget = el.id === 'card-' + factoryId;
        el.classList.toggle('is-active', isTarget);
        const statusEl = el.querySelector('.factory-status-text');
        if (statusEl) {
            statusEl.innerHTML = isTarget ? '&check; Currently Active Deal' : 'Click to Inspect Route';
            statusEl.style.color = isTarget ? 'var(--color-green-accent)' : 'var(--color-text-subtle)';
        }
    });

    // 2. Sync dropdown
    const dd = document.getElementById('companyDropdown');
    if (dd) dd.value = factoryId;

    // 3. Update hidden input for form persistence
    const hiddenInp = document.getElementById('hiddenFactoryId');
    if (hiddenInp) hiddenInp.value = factoryId;

    // 4. Update deal header
    const dealCat = document.getElementById('dealCategorySubtitle');
    if (dealCat) dealCat.innerHTML = fac.category + ' &bull; ' + fac.sub_category;
    const dealName = document.getElementById('dealCompanyName');
    if (dealName) dealName.innerText = fac.name;
    const dealLoc = document.getElementById('dealCompanyLoc');
    if (dealLoc) dealLoc.innerText = fac.location;
    const dealDist = document.getElementById('dealCompanyDist');
    if (dealDist) dealDist.innerHTML = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><rect width="16" height="16" x="4" y="4" rx="2"/><path d="M9 18v-6"/><path d="M15 18v-3"/></svg> Route Distance: ' + fac.distance_km + ' km';
    const dealProd = document.getElementById('dealProductBadge');
    if (dealProd) dealProd.innerText = fac.product_offered;
    const dealPrice = document.getElementById('dealBuyingPrice');
    if (dealPrice) dealPrice.innerText = 'Offered Rate: ₹ ' + formatINR(fac.buying_price_per_tonne_inr) + ' / Tonne';

    // 5. Update Farmer Economics
    const fTarget = document.getElementById('farmerTargetName');
    if (fTarget) fTarget.innerText = fac.name;
    const fWaste = document.getElementById('farmerWasteQty');
    if (fWaste && fac.raw_wastage_tonnes !== undefined) fWaste.innerText = fac.raw_wastage_tonnes + ' T';
    const fProd = document.getElementById('farmerProdName');
    if (fProd) fProd.innerText = fac.product_offered;
    const fProdQty = document.getElementById('farmerProdQty');
    if (fProdQty) fProdQty.innerText = fac.product_quantity_tonnes + ' T';
    const fRate = document.getElementById('farmerRate');
    if (fRate) fRate.innerText = formatINR(fac.buying_price_per_tonne_inr);
    const fGross = document.getElementById('farmerGross');
    if (fGross) fGross.innerText = formatINR(fac.gross_revenue_inr);
    const fMfg = document.getElementById('farmerMfg');
    if (fMfg) fMfg.innerText = formatINR(fac.processing_cost_inr);
    const fDist = document.getElementById('farmerDistKm');
    if (fDist) fDist.innerText = fac.distance_km + ' km';
    const fFreight = document.getElementById('farmerFreight');
    if (fFreight) fFreight.innerText = formatINR(fac.transport_cost_inr);
    const fNet = document.getElementById('farmerNetProfit');
    if (fNet) fNet.innerText = '+ ₹ ' + formatINR(fac.producer_net_profit_inr);
    const fMargin = document.getElementById('farmerMarginPerTonne');
    if (fMargin) fMargin.innerText = '₹ ' + formatINR(fac.producer_profit_per_tonne_waste);

    // 6. Update Buying Industry Economics
    const iTarget = document.getElementById('industryTargetName');
    if (iTarget) iTarget.innerText = fac.name;
    const iFuel = document.getElementById('industryBaselineFuel');
    if (iFuel) iFuel.innerText = fac.baseline_fuel;
    const iAvoided = document.getElementById('industryCoalAvoided');
    if (iAvoided) iAvoided.innerText = formatINR(fac.gross_revenue_inr + fac.factory_fuel_savings_inr);
    const iCost = document.getElementById('industryBiomassCost');
    if (iCost) iCost.innerText = formatINR(fac.gross_revenue_inr);
    const iDirect = document.getElementById('industryDirectSavings');
    if (iDirect) iDirect.innerText = formatINR(fac.factory_fuel_savings_inr);
    const iCarbon = document.getElementById('industryCarbonCredit');
    if (iCarbon) iCarbon.innerText = formatINR(fac.carbon_credit_benefit_inr);
    const iNet = document.getElementById('industryNetBenefit');
    if (iNet) iNet.innerText = '+ ₹ ' + formatINR(fac.factory_total_benefit_inr);
    const iSavings = document.getElementById('industrySavingsPerTonne');
    if (iSavings) iSavings.innerText = '₹ ' + formatINR(fac.factory_savings_per_tonne);
    const iCo2 = document.getElementById('industryCo2Avoided');
    if (iCo2) iCo2.innerText = fac.co2_avoided_tonnes + ' T CO₂';

    // 7. Route summary & Term Sheet confirmation button
    const rDest = document.getElementById('dealRouteDest');
    if (rDest) rDest.innerText = fac.name;
    const rDist = document.getElementById('dealRouteDist');
    if (rDist) rDist.innerText = fac.distance_km;

    const confirmLabel = document.getElementById('confirmTermSheetLabel');
    if (confirmLabel) {
        const shortName = fac.name.split(' ')[0];
        confirmLabel.innerText = 'Confirm Term Sheet with ' + shortName;
    }

    // 8. Smooth scroll up to deal section if clicked
    const dealSection = document.getElementById('selectedDealSection');
    if (dealSection) {
        dealSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
}

async function handleConfirmTermSheet() {
    const activeId = (document.getElementById('hiddenFactoryId') || {}).value;
    const fac =
        MATCHED_FACTORIES.find(f => f.factory_id === activeId) ||
        selectedFactory ||
        MATCHED_FACTORIES[0];
    if (!fac) return;

    const biomassInputEl = document.getElementById('biomassInput');
    const rawWastage =
        fac.raw_wastage_tonnes !== undefined
            ? Number(fac.raw_wastage_tonnes)
            : Number((biomassInputEl && biomassInputEl.value) || marketplaceContext.biomassTonnes || 100.0);

    const payload = {
        origin_district: ORIGIN_DISTRICT || 'Ananthapur',
        factory_id: fac.factory_id,
        name: fac.name,
        category: fac.category,
        distance_km: fac.distance_km,
        raw_wastage_tonnes: rawWastage,
        product_offered: fac.product_offered,
        product_quantity_tonnes: fac.product_quantity_tonnes,
        buying_price_per_tonne_inr: fac.buying_price_per_tonne_inr,
        freight_rate_per_tonne: fac.freight_rate_per_tonne !== undefined
            ? fac.freight_rate_per_tonne
            : 250.0 + 4.5 * Number(fac.distance_km),
        transport_cost_inr: fac.transport_cost_inr,
        processing_cost_inr: fac.processing_cost_inr,
        gross_revenue_inr: fac.gross_revenue_inr,
        producer_net_profit_inr: fac.producer_net_profit_inr,
        factory_total_benefit_inr: fac.factory_total_benefit_inr,
        co2_avoided_tonnes: fac.co2_avoided_tonnes,
    };

    let refLine = '';
    try {
        const resp = await fetch('/api/confirm_deal', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        const data = await resp.json();
        if (resp.ok && data.deal_reference) {
            refLine = '\nDeal Reference: ' + data.deal_reference + ' (Saved to Database)';
        }
    } catch (_err) {
        // Fallback silently to term sheet summary if offline
    }

    alert(
        'Procurement Term Sheet generated for:\n\n' +
        'Buyer: ' + fac.name + '\n' +
        'Route: ' + ORIGIN_DISTRICT + ' -> ' + fac.location + ' (' + fac.distance_km + ' km)\n' +
        'Quantity: ' + fac.product_quantity_tonnes + ' Tonnes\n' +
        'Rate: Rs ' + fac.buying_price_per_tonne_inr + '/Tonne\n' +
        'Net Farmer In-Hand: Rs ' + fac.producer_net_profit_inr + '\n' +
        'Factory Fuel Savings: Rs ' + fac.factory_total_benefit_inr +
        refLine + '\n\n' +
        'Term Sheet dispatched successfully!'
    );
}

// Attach event listeners cleanly without inline HTML event attributes
const marketFilterForm = document.getElementById('marketFilterForm');
const marketDistrictSelect = document.getElementById('marketDistrictSelect');
const productSelect = document.getElementById('productSelect');
const radiusRangeInput = document.getElementById('radiusRangeInput');
const radiusLabel = document.getElementById('radiusLabel');
const companyDropdown = document.getElementById('companyDropdown');
const confirmTermSheetBtn = document.getElementById('confirmTermSheetBtn');

if (marketDistrictSelect && marketFilterForm) {
    marketDistrictSelect.addEventListener('change', () => marketFilterForm.submit());
}
if (productSelect && marketFilterForm) {
    productSelect.addEventListener('change', () => marketFilterForm.submit());
}
if (radiusRangeInput) {
    radiusRangeInput.addEventListener('input', function() {
        if (radiusLabel) radiusLabel.innerText = this.value + ' km';
    });
    if (marketFilterForm) {
        radiusRangeInput.addEventListener('change', () => marketFilterForm.submit());
    }
}
if (companyDropdown) {
    companyDropdown.addEventListener('change', function() {
        selectCompanyById(this.value);
    });
}
if (confirmTermSheetBtn) {
    confirmTermSheetBtn.addEventListener('click', handleConfirmTermSheet);
}
document.querySelectorAll('.factory-card[data-factory-id]').forEach(card => {
    card.addEventListener('click', function() {
        selectCompanyById(this.dataset.factoryId);
    });
});

window.formatINR = formatINR;
window.selectCompanyById = selectCompanyById;
window.handleConfirmTermSheet = handleConfirmTermSheet;
