document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // INISIALISASI ICON
    // =====================================

    if (window.lucide) {
        lucide.createIcons();
    }


    // =====================================
    // TANGGAL OTOMATIS
    // =====================================

    const currentDate = document.getElementById("currentDate");

    function updateDate() {

        const today = new Date();

        const options = {
            weekday: "long",
            day: "numeric",
            month: "long",
            year: "numeric"
        };

        if (currentDate) {
            currentDate.textContent =
                today.toLocaleDateString("id-ID", options);
        }
    }

    updateDate();

    setInterval(updateDate, 60000);


    // =====================================
    // SIDEBAR RESPONSIVE
    // =====================================

    const sidebar = document.getElementById("sidebar");

    const menuToggle = document.getElementById("menuToggle");

    const sidebarOverlay = document.getElementById(
        "sidebarOverlay"
    );

    const mobileScreen = window.matchMedia(
        "(max-width: 1024px)"
    );


    function openSidebar() {

        if (!sidebar || !sidebarOverlay || !mobileScreen.matches) {
            return;
        }

        sidebar.classList.add("show");

        sidebarOverlay.classList.add("show");

        document.body.style.overflow = "hidden";

        sidebar.inert = false;

        if (menuToggle) {
            menuToggle.setAttribute("aria-expanded", "true");
        }

        const firstMenu = sidebar.querySelector(".menu-item");

        if (firstMenu) {
            firstMenu.focus();
        }
    }


    function closeSidebar() {

        if (!sidebar || !sidebarOverlay) {
            return;
        }

        sidebar.classList.remove("show");

        sidebarOverlay.classList.remove("show");

        document.body.style.overflow = "";

        sidebar.inert = mobileScreen.matches;

        if (menuToggle) {
            menuToggle.setAttribute("aria-expanded", "false");
        }
    }


    if (menuToggle && sidebar) {

        menuToggle.setAttribute("aria-controls", "sidebar");

        menuToggle.addEventListener("click", function () {

            if (sidebar.classList.contains("show")) {
                closeSidebar();
            } else {
                openSidebar();
            }

        });
    }


    // Menutup sidebar saat area luar diklik

    if (sidebarOverlay) {

        sidebarOverlay.addEventListener("click", function () {

            closeSidebar();

            if (menuToggle) {
                menuToggle.focus();
            }

        });
    }


    // Menutup sidebar menggunakan tombol Escape

    document.addEventListener("keydown", function (event) {

        if (
            event.key === "Escape" &&
            sidebar &&
            sidebar.classList.contains("show")
        ) {

            closeSidebar();

            if (menuToggle) {
                menuToggle.focus();
            }
        }

    });


    // Menyesuaikan sidebar dengan ukuran layar

    mobileScreen.addEventListener("change", closeSidebar);

    closeSidebar();


    // =====================================
    // MENU NAVIGASI
    // =====================================

    const menuItems = document.querySelectorAll(".menu-item");

    menuItems.forEach(function (item) {

        item.addEventListener("click", function () {

            if (mobileScreen.matches) {
                closeSidebar();
            }

        });

    });


    // =====================================
    // NOTIFIKASI OTOMATIS
    // =====================================

    const alerts = document.querySelectorAll(".alert");

    alerts.forEach(function (alert) {

        alert.setAttribute("role", "status");

        if (
            alert.classList.contains("alert-danger") ||
            alert.classList.contains("alert-error")
        ) {
            return;
        }

        setTimeout(function () {

            alert.style.transition = "opacity 0.3s ease";

            alert.style.opacity = "0";

            setTimeout(function () {
                alert.remove();
            }, 300);

        }, 4000);

    });


    // =====================================
    // KONFIRMASI HAPUS DATA
    // =====================================

    const deleteForms = document.querySelectorAll(
        ".delete-form"
    );

    deleteForms.forEach(function (form) {

        form.addEventListener("submit", function (event) {

            const namaData = form.dataset.nama || "data ini";

            const konfirmasi = confirm(
                "Apakah Anda yakin ingin menghapus " +
                namaData + "?"
            );

            if (!konfirmasi) {
                event.preventDefault();
            }

        });

    });


    // =====================================
    // PENCARIAN DAN FILTER TABEL
    // =====================================

    const searchInput = document.getElementById("searchInput");

    const filterSelect = document.getElementById("filterSelect");

    const dataTable = document.getElementById("dataTable");


    function filterTable() {

        if (!dataTable) {
            return;
        }

        const keyword = searchInput
            ? searchInput.value.toLowerCase().trim()
            : "";

        const filterValue = filterSelect
            ? filterSelect.value.toLowerCase().trim()
            : "";

        const rows = dataTable.querySelectorAll(
            "tbody tr:not(.empty-row)"
        );

        let visibleRows = 0;


        rows.forEach(function (row) {

            const text = row.textContent.toLowerCase();

            const kategori = (
                row.dataset.filter || ""
            ).toLowerCase();

            const matchSearch = text.includes(keyword);

            const matchFilter =
                filterValue === "" ||
                kategori === filterValue;


            if (matchSearch && matchFilter) {

                row.style.display = "";

                visibleRows++;

            } else {

                row.style.display = "none";

            }

        });


        // Pesan ketika data tidak ditemukan

        let emptyRow = dataTable.querySelector(".empty-row");

        if (visibleRows === 0) {

            if (!emptyRow && dataTable.tBodies.length > 0) {

                emptyRow = document.createElement("tr");

                emptyRow.classList.add("empty-row");

                const cell = document.createElement("td");

                cell.colSpan = dataTable.querySelectorAll(
                    "thead th"
                ).length || 1;

                cell.textContent = "Data tidak ditemukan.";

                emptyRow.appendChild(cell);

                dataTable.tBodies[0].appendChild(emptyRow);
            }

            if (emptyRow) {
                emptyRow.style.display = "";
            }

        } else if (emptyRow) {

            emptyRow.style.display = "none";

        }


        // Menampilkan jumlah hasil pencarian

        const resultCount = document.getElementById(
            "resultCount"
        );

        if (resultCount) {

            resultCount.textContent =
                "Menampilkan " + visibleRows +
                " dari " + rows.length + " data";

        }

    }


    if (searchInput) {

        searchInput.addEventListener("input", filterTable);

    }


    if (filterSelect) {

        filterSelect.addEventListener("change", filterTable);

    }


    if (dataTable) {

        filterTable();

    }


    // =====================================
    // VALIDASI INPUT JUMLAH
    // =====================================

    const jumlahInput = document.getElementById("jumlah");

    if (jumlahInput) {

        jumlahInput.addEventListener("input", function () {

            const jumlah = Number(this.value);

            const stok = this.getAttribute("max");

            this.setCustomValidity("");


            if (this.value === "") {
                return;
            }


            if (jumlah < 1 || !Number.isInteger(jumlah)) {

                this.setCustomValidity(
                    "Jumlah harus berupa bilangan bulat minimal 1."
                );

            } else if (stok !== null && jumlah > Number(stok)) {

                this.setCustomValidity(
                    "Jumlah melebihi batas stok yang tersedia."
                );

            }

        });

    }

});