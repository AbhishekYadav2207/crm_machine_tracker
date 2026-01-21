document.addEventListener('DOMContentLoaded', () => {
    loadSummaryStats();
    setupStateClickHandlers();
});

function loadSummaryStats() {
    fetch('/api/stats/summary')
        .then(response => response.json())
        .then(data => {
            // Animate numbers
            animateValue("kpi-total-chcs", 0, data.total_chcs, 1000);
            animateValue("kpi-total-machines", 0, data.total_machines, 1000);
            animateValue("kpi-total-bookings", 0, data.total_bookings, 1000);
            document.getElementById('kpi-total-hours').innerText = data.total_hours;
        })
        .catch(err => console.error(err));
}

function animateValue(id, start, end, duration) {
    if (!document.getElementById(id)) return;
    let range = end - start;
    let current = start;
    let increment = end > start ? 1 : -1;
    let stepTime = Math.abs(Math.floor(duration / range));
    let obj = document.getElementById(id);
    let timer = setInterval(function () {
        current += increment;
        obj.innerHTML = current;
        if (current == end) {
            clearInterval(timer);
        }
    }, stepTime > 0 ? stepTime : 10);
}

function setupStateClickHandlers() {
    document.querySelectorAll('.state-card').forEach(card => {
        card.addEventListener('click', function () {
            // Highlight active
            document.querySelectorAll('.state-card').forEach(c => c.classList.remove('active'));
            this.classList.add('active');

            const stateName = this.dataset.state;
            loadDistrictDetails(stateName);
        });
    });
}

function loadDistrictDetails(stateName) {
    const container = document.getElementById('district-details-container');
    container.innerHTML = '<div class="text-center"><div class="spinner-border text-primary"></div></div>'; // Loading

    fetch(`/api/state/${stateName}/districts`)
        .then(res => res.json())
        .then(data => {
            let html = `<h4>${stateName} Overview</h4><div class="table-responsive"><table class="table table-dark table-hover"><thead><tr><th>District</th><th>Machines</th><th>Hours</th></tr></thead><tbody>`;

            data.forEach(d => {
                html += `<tr class="district-row" onclick="openDetailPanel('District Stats', '${d.name} has ${d.machines} machines used for ${d.hours} hours.')">
                    <td>${d.name}</td>
                    <td>${d.machines}</td>
                    <td>${d.hours}</td>
                </tr>`;
            });

            html += '</tbody></table></div>';
            container.innerHTML = html;
            container.classList.add('animate-fade-in');
        });
}

function openDetailPanel(title, content) {
    const panel = document.getElementById('detail-panel');
    document.getElementById('panel-title').innerText = title;
    document.getElementById('panel-content').innerHTML = `<p>${content}</p><p class="text-muted">More interactive drills downs coming...</p>`;
    panel.classList.add('open');
}

function closePanel() {
    document.getElementById('detail-panel').classList.remove('open');
}
