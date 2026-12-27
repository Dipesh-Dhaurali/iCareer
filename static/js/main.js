document.addEventListener("DOMContentLoaded", function () {
    // 1. SweetAlert2 confirmation for forms with data-confirm
    document.querySelectorAll("form[data-confirm]").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            if (form.dataset.confirmed === "true") {
                return;
            }
            event.preventDefault();

            Swal.fire({
                title: form.dataset.confirmTitle || "Are you sure?",
                text: form.dataset.confirm || "Please confirm this action.",
                icon: form.dataset.confirmIcon || "warning",
                showCancelButton: true,
                confirmButtonColor: "#2563eb",
                cancelButtonColor: "#64748b",
                confirmButtonText: form.dataset.confirmBtn || "Yes, proceed",
            }).then(function (result) {
                if (result.isConfirmed) {
                    form.dataset.confirmed = "true";
                    form.submit();
                }
            });
        });
    });

    // 2. Client-side CV format/size check (backend remains authoritative)
    const maxCvBytes = 5 * 1024 * 1024;
    const allowedCvExts = ["pdf", "png", "jpg", "jpeg", "webp", "gif", "bmp"];
    document.querySelectorAll('input[type="file"][accept*=".pdf"]').forEach(function (input) {
        input.addEventListener("change", function () {
            const file = input.files && input.files[0];
            if (!file) return;

            const ext = file.name.toLowerCase().split(".").pop();
            if (!allowedCvExts.includes(ext)) {
                input.value = "";
                Swal.fire({
                    icon: "error",
                    title: "Invalid CV File",
                    text: "Please select a PDF or image file (PNG, JPG, JPEG, WEBP, GIF, BMP).",
                    confirmButtonColor: "#2563eb",
                });
                return;
            }
            if (file.size > maxCvBytes) {
                input.value = "";
                Swal.fire({
                    icon: "error",
                    title: "File Too Large",
                    text: "CV file size must not exceed 5 MB.",
                    confirmButtonColor: "#2563eb",
                });
            }
        });
    });

    // 3. Collapsible Dashboard Sidebar
    const sidebar = document.getElementById("appSidebar");
    const main = document.getElementById("appMain");
    const toggleBtn = document.getElementById("sidebarToggle");

    if (sidebar && main && toggleBtn) {
        if (window.innerWidth >= 992 && localStorage.getItem("icareer_sidebar_collapsed") === "true") {
            sidebar.classList.add("collapsed");
            main.classList.add("expanded");
        }

        toggleBtn.addEventListener("click", function () {
            if (window.innerWidth < 992) {
                sidebar.classList.toggle("mobile-open");
            } else {
                const isCollapsed = sidebar.classList.toggle("collapsed");
                main.classList.toggle("expanded", isCollapsed);
                localStorage.setItem("icareer_sidebar_collapsed", isCollapsed ? "true" : "false");
            }
        });
    }
});
