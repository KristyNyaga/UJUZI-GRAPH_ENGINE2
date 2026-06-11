document.addEventListener('DOMContentLoaded', function () {
    const scanForm = document.getElementById('scanForm');
    const scanBtn = document.getElementById('scanBtn');

    if (scanForm && scanBtn) {
        scanForm.addEventListener('submit', function () {
            scanBtn.classList.add('loading');
            scanBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Scanning...';
        });
    }

    const renameModal = document.getElementById('renameModal');
    if (renameModal) {
        renameModal.addEventListener('show.bs.modal', function (event) {
            const button = event.relatedTarget;
            const resumeId = button.getAttribute('data-resume-id');
            const title = button.getAttribute('data-title');
            const form = document.getElementById('renameForm');
            const input = document.getElementById('renameInput');

            if (form && resumeId) {
                form.action = '/resumes/' + resumeId + '/rename/';
            }
            if (input && title) {
                input.value = title;
            }
        });
    }

});
