/**
 * Cisco DNA Center (Catalyst Center) - Automation & Assurance Frontend Logic
 * Incorporates Chart.js analytics telemetry, tab management, search, and live backend execution.
 */

// Global Chart Instances
let throughputChart = null;
let healthDistChart = null;
let latencyChart = null;
let interfacesChart = null;

// Clock Updater
function updateClock() {
    const clockElem = document.getElementById("live-time");
    if (clockElem) {
        const now = new Date();
        clockElem.textContent = now.toTimeString().split(" ")[0] + " UTC";
    }
}
setInterval(updateClock, 1000);
updateClock();

/**
 * Tab Navigation Switcher
 */
function switchDnacTab(tabName, linkElem) {
    // Hide all panes
    document.querySelectorAll(".dnac-tab-pane").forEach(pane => {
        pane.classList.add("d-none");
    });

    // Remove active class from all links
    document.querySelectorAll(".dnac-nav .nav-link").forEach(link => {
        link.classList.remove("active");
    });

    // Show target pane
    const targetPane = document.getElementById(`pane-${tabName}`);
    if (targetPane) {
        targetPane.classList.remove("d-none");
    }

    // Set active link
    if (linkElem) {
        linkElem.classList.add("active");
    }

    // Resize charts if switching back to assurance tab
    if (tabName === 'assurance') {
        setTimeout(() => {
            if (throughputChart) throughputChart.resize();
            if (healthDistChart) healthDistChart.resize();
            if (latencyChart) latencyChart.resize();
            if (interfacesChart) interfacesChart.resize();
        }, 100);
    }

    // Close mobile sidebar if open
    const sidebar = document.getElementById("dnac-sidebar");
    if (sidebar && sidebar.classList.contains("show")) {
        sidebar.classList.remove("show");
    }
}

/**
 * Toggle Mobile Sidebar
 */
function toggleSidebar() {
    const sidebar = document.getElementById("dnac-sidebar");
    if (sidebar) {
        sidebar.classList.toggle("show");
    }
}

/**
 * Global Search Device Filter
 */
function filterDevices(searchTerm) {
    searchTerm = searchTerm.toLowerCase();
    const rows = document.querySelectorAll("#inventory-tbody tr");
    rows.forEach(row => {
        const text = row.innerText.toLowerCase();
        row.style.display = text.includes(searchTerm) ? "" : "none";
    });
}

/**
 * Initialize Cisco DNA Assurance Analytics Charts
 */
function initializeAnalyticsCharts() {
    // 1. Throughput Telemetry Area Chart
    const ctxThroughput = document.getElementById("chart-throughput");
    if (ctxThroughput) {
        throughputChart = new Chart(ctxThroughput, {
            type: "line",
            data: {
                labels: ["15:00", "15:02", "15:04", "15:06", "15:08", "15:10", "15:12", "15:14"],
                datasets: [
                    {
                        label: "Inbound (Mbps)",
                        data: [24.5, 32.1, 28.7, 45.2, 58.4, 42.1, 51.6, 64.2],
                        borderColor: "#00BCEB",
                        backgroundColor: "rgba(0, 188, 235, 0.12)",
                        fill: true,
                        tension: 0.35,
                        borderWidth: 2,
                        pointRadius: 3,
                        pointHoverRadius: 6
                    },
                    {
                        label: "Outbound (Mbps)",
                        data: [18.2, 26.4, 22.0, 38.9, 49.1, 35.8, 43.2, 54.7],
                        borderColor: "#049FD9",
                        backgroundColor: "rgba(4, 159, 217, 0.06)",
                        fill: true,
                        tension: 0.35,
                        borderWidth: 2,
                        pointRadius: 3,
                        pointHoverRadius: 6
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "top",
                        labels: { boxWidth: 12, font: { size: 11 } }
                    },
                    tooltip: {
                        mode: "index",
                        intersect: false
                    }
                },
                scales: {
                    x: {
                        grid: { color: "#F1F5F9" },
                        ticks: { font: { size: 10 } }
                    },
                    y: {
                        grid: { color: "#E2E8F0" },
                        ticks: {
                            font: { size: 10 },
                            callback: value => value + " Mbps"
                        }
                    }
                }
            }
        });
    }

    // 2. Health Distribution Doughnut Chart
    const ctxHealth = document.getElementById("chart-health-distribution");
    if (ctxHealth) {
        healthDistChart = new Chart(ctxHealth, {
            type: "doughnut",
            data: {
                labels: ["Good Health", "Fair Health", "Poor Health"],
                datasets: [{
                    data: [100, 0, 0],
                    backgroundColor: ["#10B981", "#F59E0B", "#EF4444"],
                    borderWidth: 2,
                    borderColor: "#FFFFFF"
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "75%",
                plugins: {
                    legend: { display: false }
                }
            }
        });
    }

    // 3. Device Response Time & RTT Latency Bar Chart
    const ctxLatency = document.getElementById("chart-latency");
    if (ctxLatency) {
        latencyChart = new Chart(ctxLatency, {
            type: "bar",
            data: {
                labels: ["FastAPI Controller", "Arista cEOS (eAPI)", "FRRouting (SSH)"],
                datasets: [{
                    label: "RTT Latency (ms)",
                    data: [0.4, 6.2, 12.5],
                    backgroundColor: [
                        "rgba(0, 188, 235, 0.8)",
                        "rgba(4, 159, 217, 0.8)",
                        "rgba(16, 185, 129, 0.8)"
                    ],
                    borderRadius: 4
                }]
            },
            options: {
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: {
                        grid: { color: "#E2E8F0" },
                        ticks: {
                            callback: value => value + " ms"
                        }
                    },
                    y: {
                        grid: { display: false }
                    }
                }
            }
        });
    }

    // 4. Interface Packet Distribution Doughnut Chart
    const ctxInterfaces = document.getElementById("chart-interfaces");
    if (ctxInterfaces) {
        interfacesChart = new Chart(ctxInterfaces, {
            type: "doughnut",
            data: {
                labels: ["eth0 (Fabric)", "Ethernet1 (Uplink)", "lo100 (Loopback)", "Management0 (API)"],
                datasets: [{
                    data: [45, 35, 12, 8],
                    backgroundColor: ["#00BCEB", "#049FD9", "#10B981", "#F59E0B"],
                    borderWidth: 2,
                    borderColor: "#FFFFFF"
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "right",
                        labels: { boxWidth: 10, font: { size: 10 } }
                    }
                }
            }
        });
    }
}

/**
 * Fetch and Refresh Live Telemetry from Backend
 */
async function refreshAllTelemetry() {
    const spinner = document.getElementById("refresh-spinner");
    if (spinner) spinner.classList.add("fa-spin");

    try {
        const response = await fetch("/api/analytics/telemetry");
        if (response.ok) {
            const data = await response.json();

            // Update Header & Gauge Health Score
            const headerScore = document.getElementById("header-health-score");
            const gaugeScore = document.getElementById("gauge-network-score");
            if (headerScore) headerScore.textContent = `${data.overall_health_score}%`;
            if (gaugeScore) gaugeScore.textContent = `${data.overall_health_score}%`;

            // Update Throughput Chart
            if (throughputChart && data.traffic_timeline) {
                throughputChart.data.labels = data.traffic_timeline.labels;
                throughputChart.data.datasets[0].data = data.traffic_timeline.ingress_mbps;
                throughputChart.data.datasets[1].data = data.traffic_timeline.egress_mbps;
                throughputChart.update();
            }

            // Update Latency Chart
            if (latencyChart && data.latency_metrics) {
                latencyChart.data.labels = data.latency_metrics.devices;
                latencyChart.data.datasets[0].data = data.latency_metrics.latency_ms;
                latencyChart.update();
            }
        }
    } catch (err) {
        console.warn("Telemetry refresh error:", err);
    } finally {
        if (spinner) {
            setTimeout(() => spinner.classList.remove("fa-spin"), 400);
        }
    }
}

/**
 * Syntax highlighting for JSON output
 */
function syntaxHighlight(json) {
    if (typeof json !== 'string') {
        json = JSON.stringify(json, undefined, 2);
    }
    json = json.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    return json.replace(
        /("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+\-]?\d+)?)/g,
        function (match) {
            let cls = 'json-number';
            if (/^"/.test(match)) {
                if (/:$/.test(match)) {
                    cls = 'json-key';
                } else {
                    cls = 'json-string';
                }
            } else if (/true|false/.test(match)) {
                cls = 'json-boolean';
            } else if (/null/.test(match)) {
                cls = 'json-null';
            }
            return '<span class="' + cls + '">' + match + '</span>';
        }
    );
}

/**
 * Universal Action Dispatcher
 */
async function executeAction(section, endpoint, method = 'GET', body = null) {
    const loader = document.getElementById(`loader-${section}`);
    const statusBadge = document.getElementById(`status-${section}`);
    const timeBadge = document.getElementById(`time-${section}`);
    const outputElem = document.getElementById(`output-${section}`);
    const errorBox = document.getElementById(`error-${section}`);
    const labelElem = document.getElementById(`label-${section}`);

    // Update UI to loading state
    if (loader) loader.classList.remove('d-none');
    if (errorBox) errorBox.classList.add('d-none');
    if (statusBadge) {
        statusBadge.textContent = 'EXECUTING';
        statusBadge.className = 'badge bg-primary';
    }
    if (labelElem) labelElem.textContent = `${method} ${endpoint}`;

    const startTime = performance.now();

    try {
        const options = {
            method: method,
            headers: {
                'Accept': 'application/json',
                'Content-Type': 'application/json'
            }
        };

        if (body && (method === 'POST' || method === 'PUT')) {
            options.body = JSON.stringify(body);
        }

        const response = await fetch(endpoint, options);
        const data = await response.json();
        const durationMs = Math.round(performance.now() - startTime);

        // Update timestamp
        const now = new Date();
        const timeStr = now.toLocaleTimeString() + ` (${durationMs}ms)`;
        if (timeBadge) timeBadge.textContent = timeStr;

        if (response.ok && (data.success !== false)) {
            // Success
            if (statusBadge) {
                statusBadge.textContent = 'SUCCESS';
                statusBadge.className = 'badge bg-success';
            }

            if (outputElem) {
                if (data.output && typeof data.output === 'string') {
                    outputElem.textContent = data.output;
                } else if (typeof data === 'object') {
                    outputElem.innerHTML = syntaxHighlight(data);
                } else {
                    outputElem.textContent = String(data);
                }
            }
        } else {
            // Error
            if (statusBadge) {
                statusBadge.textContent = 'ERROR';
                statusBadge.className = 'badge bg-danger';
            }

            const errorText = data.error || data.detail || `HTTP Error ${response.status}: ${response.statusText}`;
            if (errorBox) {
                errorBox.textContent = `Error: ${errorText}`;
                errorBox.classList.remove('d-none');
            }

            if (outputElem) {
                outputElem.innerHTML = syntaxHighlight(data);
            }
        }
    } catch (err) {
        const durationMs = Math.round(performance.now() - startTime);
        if (timeBadge) timeBadge.textContent = new Date().toLocaleTimeString() + ` (${durationMs}ms)`;
        if (statusBadge) {
            statusBadge.textContent = 'FAILED';
            statusBadge.className = 'badge bg-danger';
        }
        if (errorBox) {
            errorBox.textContent = `Network Exception: ${err.message}. Ensure backend services are running.`;
            errorBox.classList.remove('d-none');
        }
        if (outputElem) {
            outputElem.textContent = `Request failed to complete:\n${err.stack || err.message}`;
        }
    } finally {
        if (loader) loader.classList.add('d-none');
    }
}

/**
 * Configure Loopback on Router
 */
function configureRouterLoopback() {
    const ifaceName = document.getElementById("router-loopback-name").value.trim() || "lo100";
    const ipAddress = document.getElementById("router-loopback-ip").value.trim() || "10.10.10.10/32";

    executeAction('router', '/router/configure-loopback', 'POST', {
        interface: ifaceName,
        ip_address: ipAddress
    });
}

/**
 * Verify Loopback on Router
 */
function verifyRouterLoopback() {
    const ifaceName = document.getElementById("router-loopback-name").value.trim() || "lo100";
    executeAction('router', `/router/verify-loopback?interface=${encodeURIComponent(ifaceName)}`, 'GET');
}

/**
 * Configure Interface Description on Switch
 */
function configureSwitchDescription() {
    const ifaceName = document.getElementById("switch-iface-name").value.trim() || "Ethernet1";
    const ifaceDesc = document.getElementById("switch-iface-desc").value.trim() || "High-Speed Backbone to FRR Router";

    executeAction('switch', '/switch/configure-description', 'POST', {
        interface: ifaceName,
        description: ifaceDesc
    });
}

/**
 * Verify Configuration on Switch
 */
function verifySwitchConfiguration() {
    const ifaceName = document.getElementById("switch-iface-name").value.trim() || "Ethernet1";
    executeAction('switch', `/switch/verify?interface=${encodeURIComponent(ifaceName)}`, 'GET');
}

/**
 * Copy Result to Clipboard
 */
function copyResult(elemId) {
    const text = document.getElementById(elemId)?.innerText || "";
    if (text) {
        navigator.clipboard.writeText(text).then(() => {
            alert("CLI Output copied to clipboard!");
        }).catch(err => {
            console.error("Clipboard copy failed: ", err);
        });
    }
}

// Initialize on DOM Ready
document.addEventListener("DOMContentLoaded", () => {
    initializeAnalyticsCharts();
    refreshAllTelemetry();
});
