// Database Explorer progressive enhancement
document.addEventListener('DOMContentLoaded', function () {
    const limitSelect = document.getElementById('dbLimitSelect');
    if (limitSelect && limitSelect.form) {
        limitSelect.addEventListener('change', function () {
            this.form.submit();
        });
    }
});
