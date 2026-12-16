/* ==========================================================================
   СветоТех · клиентские сценарии
   — динамическая фильтрация списка партнёров без перезагрузки страницы;
   — предупреждение о несохранённых изменениях;
   — предпросмотр логотипа;
   — фокус на первом поле с ошибкой.
   ========================================================================== */

(function () {
    "use strict";

    /* ----------------------------------------------------------------------
       Динамический поиск и фильтрация
       ---------------------------------------------------------------------- */
    const filterForm = document.getElementById("filter-form");
    const results = document.getElementById("partners-results");

    if (filterForm && results && window.fetch) {
        let timer = null;
        let controller = null;

        const buildUrl = () => {
            const url = new URL(filterForm.action, window.location.origin);
            const data = new FormData(filterForm);
            for (const [key, value] of data.entries()) {
                const trimmed = String(value).trim();
                if (trimmed) {
                    url.searchParams.set(key, trimmed);
                }
            }
            return url;
        };

        const updateResults = () => {
            const url = buildUrl();

            if (controller) {
                controller.abort();
            }
            controller = new AbortController();

            results.classList.add("is-loading");
            results.setAttribute("aria-busy", "true");

            fetch(url.toString(), {
                headers: { "X-Requested-With": "XMLHttpRequest" },
                signal: controller.signal,
            })
                .then((response) => {
                    if (!response.ok) {
                        throw new Error("HTTP " + response.status);
                    }
                    return response.text();
                })
                .then((html) => {
                    results.innerHTML = html;
                    window.history.replaceState(null, "", url.toString());
                })
                .catch((error) => {
                    if (error.name !== "AbortError") {
                        // Если AJAX недоступен, выполняем обычный переход.
                        window.location.href = url.toString();
                    }
                })
                .finally(() => {
                    results.classList.remove("is-loading");
                    results.setAttribute("aria-busy", "false");
                });
        };

        const scheduleUpdate = () => {
            window.clearTimeout(timer);
            timer = window.setTimeout(updateResults, 260);
        };

        const searchInput = filterForm.querySelector('input[name="q"]');
        const typeSelect = filterForm.querySelector('select[name="type"]');

        if (searchInput) {
            searchInput.addEventListener("input", scheduleUpdate);
        }
        if (typeSelect) {
            typeSelect.addEventListener("change", updateResults);
        }

        filterForm.addEventListener("submit", (event) => {
            event.preventDefault();
            updateResults();
        });
    }

    /* ----------------------------------------------------------------------
       Защита от потери несохранённых изменений
       ---------------------------------------------------------------------- */
    const guardedForm = document.querySelector("[data-guard-unsaved]");
    if (guardedForm) {
        let dirty = false;

        const markDirty = () => {
            dirty = true;
        };

        guardedForm.addEventListener("input", markDirty);
        guardedForm.addEventListener("change", markDirty);
        guardedForm.addEventListener("submit", () => {
            dirty = false;
        });

        window.addEventListener("beforeunload", (event) => {
            if (!dirty) {
                return;
            }
            event.preventDefault();
            event.returnValue = "";
        });

        document.querySelectorAll("[data-confirm-cancel]").forEach((link) => {
            link.addEventListener("click", (event) => {
                if (!dirty) {
                    return;
                }
                const confirmed = window.confirm(
                    "В форме есть несохранённые изменения. Выйти без сохранения?"
                );
                if (!confirmed) {
                    event.preventDefault();
                }
            });
        });
    }

    /* ----------------------------------------------------------------------
       Предпросмотр логотипа
       ---------------------------------------------------------------------- */
    const logoInput = document.querySelector('input[name="logo"]');
    const previewBox = document.querySelector("[data-logo-preview]");
    if (logoInput && previewBox) {
        const image = previewBox.querySelector("[data-logo-image]");
        const initials = previewBox.querySelector("[data-logo-initials]");

        logoInput.addEventListener("change", () => {
            const file = logoInput.files && logoInput.files[0];
            if (!file || !image) {
                return;
            }
            const reader = new FileReader();
            reader.addEventListener("load", () => {
                image.src = String(reader.result);
                image.hidden = false;
                if (initials) {
                    initials.hidden = true;
                }
            });
            reader.readAsDataURL(file);
        });
    }

    /* ----------------------------------------------------------------------
       Фокус на первом поле с ошибкой
       ---------------------------------------------------------------------- */
    const firstError = document.querySelector(".field--error .input");
    if (firstError) {
        firstError.focus({ preventScroll: false });
    }
})();
