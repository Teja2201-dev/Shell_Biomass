function setYear(yr) {
    const inp = document.getElementById('formYear');
    if (inp) {
        inp.value = yr;
        inp.style.borderColor = 'var(--color-green-accent)';
        inp.style.background = 'var(--color-green-light)';
        setTimeout(() => { 
            inp.style.borderColor = ''; 
            inp.style.background = '';
        }, 350);
    }
}

function filterHistoricalTable() {
    const searchInput = (document.getElementById('searchInput').value || '').toLowerCase().trim();
    const districtFilter = document.getElementById('districtFilter').value;
    const yearFilter = document.getElementById('yearFilter').value;
    const yieldFilter = document.getElementById('yieldFilter').value;

    const rows = document.querySelectorAll('#recordsTable tbody tr.data-row');
    let visibleCount = 0;

    rows.forEach(row => {
        const district = row.getAttribute('data-district');
        const year = row.getAttribute('data-year');
        const biomass = parseFloat(row.getAttribute('data-biomass'));
        const rowText = row.innerText.toLowerCase();

        const matchesSearch = !searchInput || rowText.includes(searchInput);
        const matchesDistrict = (districtFilter === 'ALL') || (district === districtFilter);
        const matchesYear = (yearFilter === 'ALL') || (year === yearFilter);

        let matchesYield = true;
        if (yieldFilter === 'HIGH') {
            matchesYield = biomass >= 200;
        } else if (yieldFilter === 'MEDIUM') {
            matchesYield = biomass >= 100 && biomass < 200;
        } else if (yieldFilter === 'LOW') {
            matchesYield = biomass < 100;
        }

        if (matchesSearch && matchesDistrict && matchesYear && matchesYield) {
            row.style.display = '';
            visibleCount++;
        } else {
            row.style.display = 'none';
        }
    });

    const badge = document.getElementById('filterCountBadge');
    if (badge) {
        badge.innerText = `Showing ${visibleCount} of ${rows.length} Records`;
        if (visibleCount === 0) {
            badge.className = 'badge badge-danger';
        } else {
            badge.className = 'badge badge-success';
        }
    }
}

function resetFilters() {
    document.getElementById('searchInput').value = '';
    document.getElementById('districtFilter').value = 'ALL';
    document.getElementById('yearFilter').value = 'ALL';
    document.getElementById('yieldFilter').value = 'ALL';
    filterHistoricalTable();
}

window.setYear = setYear;
window.filterHistoricalTable = filterHistoricalTable;
window.resetFilters = resetFilters;
