document.addEventListener("DOMContentLoaded", function () {
    const confirmForms = document.querySelectorAll("form[data-confirm]");

    confirmForms.forEach(function (form) {
        form.addEventListener("submit", function (event) {
            if (form.dataset.confirmed === "true") {
                return;
            }
            event.preventDefault();

            const title = form.dataset.confirmTitle || "Are you sure?";
            const text = form.dataset.confirm || "Please confirm this action.";
            const confirmText = form.dataset.confirmBtn || "Yes, proceed";
            const icon = form.dataset.confirmIcon || "warning";

            Swal.fire({
                title: title,
                text: text,
                icon: icon,
                showCancelButton: true,
                confirmButtonColor: "#2563eb",
                cancelButtonColor: "#64748b",
                confirmButtonText: confirmText,
            }).then(function (result) {
                if (result.isConfirmed) {
                    form.dataset.confirmed = "true";
                    form.submit();
                }
            });
        });
    });

    const cvInputs = document.querySelectorAll('input[type="file"][accept*=".pdf"]');
    const maxCvBytes = 5 * 1024 * 1024;
    cvInputs.forEach(function (input) {
        input.addEventListener("change", function () {
            const file = input.files && input.files[0];
            if (!file) {
                return;
            }
            const isPdf = file.name.toLowerCase().endsWith(".pdf") &&
                (!file.type || file.type === "application/pdf");
            if (!isPdf) {
                input.value = "";
                Swal.fire({
                    icon: "error",
                    title: "Invalid CV File",
                    text: "Please select a valid PDF (.pdf) file.",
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
});
