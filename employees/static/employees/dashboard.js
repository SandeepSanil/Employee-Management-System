(() => {
    const searchInput = document.querySelector("#employee-search");
    const departmentFilter = document.querySelector("#department-filter");
    const statusFilter = document.querySelector("#status-filter");
    const employeeRows = Array.from(document.querySelectorAll(".employee-row"));
    const visibleCount = document.querySelector("#visible-count");
    const noResults = document.querySelector("#no-results");
    const menuToggle = document.querySelector(".menu-toggle");
    const sidebarScrim = document.querySelector(".sidebar-scrim");

    const filterEmployees = () => {
        const search = searchInput.value.trim().toLocaleLowerCase();
        const department = departmentFilter.value;
        const status = statusFilter.value;
        let visible = 0;

        employeeRows.forEach((row) => {
            const matchesSearch = row.dataset.search.includes(search);
            const matchesDepartment = !department || row.dataset.department === department;
            const matchesStatus = !status || row.dataset.status === status;
            const show = matchesSearch && matchesDepartment && matchesStatus;
            row.hidden = !show;
            if (show) visible += 1;
        });

        visibleCount.textContent = visible;
        noResults.hidden = visible !== 0 || employeeRows.length === 0;
    };

    if (searchInput && departmentFilter && statusFilter && visibleCount && noResults) {
        searchInput.addEventListener("input", filterEmployees);
        departmentFilter.addEventListener("change", filterEmployees);
        statusFilter.addEventListener("change", filterEmployees);

        document.addEventListener("keydown", (event) => {
            if (event.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) {
                event.preventDefault();
                searchInput.focus();
            }
            if (event.key === "Escape") searchInput.blur();
        });
    }

    const setNavigationOpen = (isOpen) => {
        document.body.classList.toggle("nav-open", isOpen);
        menuToggle.setAttribute("aria-expanded", String(isOpen));
    };

    if (menuToggle && sidebarScrim) {
        menuToggle.addEventListener("click", () => {
            setNavigationOpen(menuToggle.getAttribute("aria-expanded") !== "true");
        });
        sidebarScrim.addEventListener("click", () => setNavigationOpen(false));
        document.querySelectorAll(".side-nav a").forEach((link) => {
            link.addEventListener("click", () => setNavigationOpen(false));
        });
    }
})();
