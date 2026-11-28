// ==========================================
// 1. ЭЛЕМЕНТЫ И СОСТОЯНИЕ ПРИЛОЖЕНИЯ
// ==========================================

const authForm = document.getElementById("auth-form");
const switchModeButton = document.getElementById("switch-mode");
const nameGroup = document.getElementById("name-group");
const formTitle = document.getElementById("form-title");
const formDescription = document.getElementById("form-description");
const submitButton = document.getElementById("submit-button");
const authMessage = document.getElementById("auth-message");

const authSection = document.getElementById("auth-section");
const profileSection = document.getElementById("profile-section");

const objectsGrid = document.getElementById("objects-grid");
const emptyState = document.getElementById("empty-state");
const objectsCount = document.getElementById("objects-count");
const collectionList = document.getElementById("collection-list");

let currentMode = "login";
let currentSection = "saved";
let currentCollectionId = null;
let currentCollection = null;
let currentObjectType = "";
let searchTerm = "";
let sortOrder = "newest";
let searchTimer = null;
let currentUser = null;
const sharedToken = document.body.dataset.sharedToken || "";
const isSharedPage = Boolean(sharedToken);
let calendarDate = new Date();
let currentVisitRating = null;
let currentVisitObject = null;
let cachedPlanObjects = [];


// ==========================================
// 2. ОБЩИЕ ФУНКЦИИ
// ==========================================

function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}


function showMessage(element, message, success = false) {
    element.textContent = message;
    element.className = success ? "message success" : "message";
}


async function fetchJson(url, options = {}) {
    const response = await fetch(url, {
        credentials: "same-origin",
        ...options
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        if (response.status === 401) {
            throw new Error("Необходима авторизация.");
        }

        throw new Error(
            data.detail || "Не удалось выполнить запрос."
        );
    }

    return data;
}


// ==========================================
// 3. АВТОРИЗАЦИЯ
// ==========================================

async function getCsrfToken() {
    const data = await fetchJson("/api/auth/csrf/");
    return data.csrfToken;
}


async function postJson(url, payload) {
    const csrfToken = await getCsrfToken();

    return fetchJson(url, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken
        },
        body: JSON.stringify(payload)
    });
}


async function patchJson(url, payload) {
    const csrfToken = await getCsrfToken();

    return fetchJson(url, {
        method: "PATCH",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken
        },
        body: JSON.stringify(payload)
    });
}


async function deleteJson(url) {
    const csrfToken = await getCsrfToken();

    return fetchJson(url, {
        method: "DELETE",
        headers: {
            "X-CSRFToken": csrfToken
        }
    });
}


function setMode(mode) {
    currentMode = mode;

    const isRegister = mode === "register";

    nameGroup.hidden = !isRegister;

    document.getElementById("display-name").required = isRegister;

    formTitle.textContent = isRegister
        ? "Создадим аккаунт?"
        : "С возвращением!";

    formDescription.textContent = isRegister
        ? "Заполни данные, чтобы начать."
        : "Войди в свой аккаунт.";

    submitButton.textContent = isRegister
        ? "Зарегистрироваться"
        : "Войти";

    switchModeButton.textContent = isRegister
        ? "Войти"
        : "Зарегистрироваться";

    document.getElementById("switch-text").textContent = isRegister
        ? "Уже есть аккаунт?"
        : "Ещё нет аккаунта?";

    document.getElementById("password").autocomplete = isRegister
        ? "new-password"
        : "current-password";

    authForm.reset();
    showMessage(authMessage, "");
}


async function loadProfile() {
    try {
        const user = await fetchJson("/api/auth/me/");
        currentUser = user;

        if (isSharedPage) {
            authSection.hidden = true;
            profileSection.hidden = true;
            document.getElementById("top-navigation").hidden = true;
            await loadSharedCollection();
            return;
        }

        authSection.hidden = true;
        profileSection.hidden = false;
        document.getElementById("top-navigation").hidden = false;
        document.getElementById("profile-name").textContent = user.display_name;
        document.getElementById("profile-email").textContent = user.email;
        await loadDashboard();

    } catch (error) {
        currentUser = null;
        document.getElementById("top-navigation").hidden = true;
        if (isSharedPage) {
            authSection.hidden = true;
            profileSection.hidden = true;
            await loadSharedCollection();
            return;
        }
        authSection.hidden = false;
        profileSection.hidden = true;
        if (!error.message.includes("Необходима авторизация")) {
            showMessage(authMessage, error.message);
        }
    }
}


switchModeButton.addEventListener("click", () => {
    setMode(currentMode === "login" ? "register" : "login");
});


authForm.addEventListener("submit", async event => {
    event.preventDefault();

    const payload = {
        email: document.getElementById("email").value.trim(),
        password: document.getElementById("password").value
    };

    let url = "/api/auth/login/";

    if (currentMode === "register") {
        url = "/api/auth/register/";
        payload.display_name =
            document.getElementById("display-name").value.trim();
    }

    submitButton.disabled = true;
    submitButton.textContent = "Подождите...";

    try {
        const data = await postJson(url, payload);

        showMessage(authMessage, data.detail, true);
        await loadProfile();

    } catch (error) {
        showMessage(authMessage, error.message);

    } finally {
        submitButton.disabled = false;
        submitButton.textContent = currentMode === "register"
            ? "Зарегистрироваться"
            : "Войти";
    }
});


async function logout() {
    try {
        await postJson("/api/auth/logout/", {});
        setMode("login");
        await loadProfile();

    } catch (error) {
        alert(error.message);
    }
}


document.getElementById("header-logout")
    .addEventListener("click", logout);


// ==========================================
// 4. ЗАГРУЗКА КОЛЛЕКЦИЙ
// ==========================================

async function loadCollections() {
    const response = await fetchJson("/api/collections/");
    const collections = getArrayResponse(response);

    collectionList.innerHTML = "";

    if (collections.length === 0) {
        collectionList.innerHTML =
            '<p class="sidebar-empty">Коллекций пока нет</p>';
        return;
    }

    collections.forEach(collection => {
        const row = document.createElement("div");
        row.className = "collection-nav-row";

        const openButton = document.createElement("button");
        openButton.type = "button";
        openButton.className = "nav-item collection-nav-item";
        openButton.dataset.collectionId = collection.id;
        openButton.innerHTML = `
            <span aria-hidden="true">▱</span>
            <span class="collection-nav-title">${escapeHtml(collection.title)}</span>
        `;
        openButton.addEventListener("click", () => {
            openCollection(collection.id);
        });

        const deleteButton = document.createElement("button");
        deleteButton.type = "button";
        deleteButton.className = "collection-delete-button";
        deleteButton.title = "Удалить коллекцию";
        deleteButton.setAttribute(
            "aria-label",
            `Удалить коллекцию «${collection.title}»`
        );
        deleteButton.innerHTML = `
            <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                <path d="M4 7h16M10 11v6m4-6v6M6 7l1 14h10l1-14M9 7V4h6v3" />
            </svg>
        `;
        deleteButton.addEventListener("click", event => {
            event.preventDefault();
            event.stopPropagation();
            deleteCollection(collection);
        });

        row.append(openButton, deleteButton);
        collectionList.appendChild(row);
    });
}


async function deleteCollection(collection) {
    const confirmed = window.confirm(
        `Удалить коллекцию «${collection.title}»?\n\n` +
        "Будут удалены сама коллекция и связи с объектами. " +
        "Сами объекты и лайки на них останутся в общем списке сохранённых и в других коллекциях. " +
        "Это действие нельзя отменить."
    );

    if (!confirmed) return;

    const wasOpen =
        currentSection === "collection" &&
        Number(currentCollectionId) === Number(collection.id);

    try {
        await deleteJson(`/api/collections/${collection.id}/`);

        if (wasOpen) {
            await openSection("saved");
        }

        await loadCollections();

    } catch (error) {
        alert(`Не удалось удалить коллекцию. ${error.message}`);
    }
}


// Создание новой коллекции.
const collectionModal = document.getElementById("collection-modal");
const collectionForm = document.getElementById("collection-form");
const collectionFormMessage = document.getElementById("collection-form-message");
const saveCollectionButton = document.getElementById("save-collection-button");


function closeCollectionModal() {
    collectionModal.hidden = true;
    document.body.style.overflow = "";
}


document.getElementById("create-collection-button")
    .addEventListener("click", () => {
        collectionForm.reset();
        showMessage(collectionFormMessage, "");
        collectionModal.hidden = false;
        document.body.style.overflow = "hidden";
        document.getElementById("collection-title").focus();
    });


document.getElementById("close-collection-modal")
    .addEventListener("click", closeCollectionModal);


collectionModal.addEventListener("click", event => {
    if (event.target === collectionModal) {
        closeCollectionModal();
    }
});


collectionForm.addEventListener("submit", async event => {
    event.preventDefault();

    saveCollectionButton.disabled = true;
    saveCollectionButton.textContent = "Создаём...";

    try {
        const payload = {
            title: document.getElementById("collection-title").value.trim(),
            description: document.getElementById("collection-description").value.trim()
        };

        const collection = await postJson("/api/collections/", payload);

        closeCollectionModal();
        collectionForm.reset();
        await loadCollections();
        await openCollection(collection.id);

    } catch (error) {
        showMessage(collectionFormMessage, error.message);

    } finally {
        saveCollectionButton.disabled = false;
        saveCollectionButton.textContent = "Создать коллекцию";
    }
});


// ==========================================
// 5. ЗАГРУЗКА ОБЪЕКТОВ
// ==========================================

async function loadObjects() {
    let objects = [];

    if (currentSection === "collection") {
        const data = await fetchJson(
            `/api/collections/${currentCollectionId}/`
        );

        currentCollection = data;

        objects = (data.objects || []).map(item => ({
            ...item.saved_object,
            likes_count: item.likes_count || 0,
            likes: item.likes || [],
            liked_by_me: Boolean(item.liked_by_me)
        }));

        // Поиск внутри коллекции
        if (searchTerm) {
            const query = searchTerm.toLowerCase();

            objects = objects.filter(object => {
                const text = [
                    object.title,
                    object.description,
                    object.address,
                    object.cost,
                    object.comment
                ].join(" ").toLowerCase();

                return text.includes(query);
            });
        }

        // Фильтр по типу
        if (currentObjectType) {
            objects = objects.filter(
                object => object.object_type === currentObjectType
            );
        }

    } else {
        const params = new URLSearchParams();

        if (currentSection === "archive") {
            // Архив — отдельное состояние.
            params.set("archived", "true");
            params.set("status", "all");

        } else {
            // Сохранённые и посещённые — только активные объекты.
            params.set("archived", "false");

            params.set(
                "status",
                currentSection === "visited"
                    ? "visited"
                    : currentSection === "saved"
                        ? "all"
                        : "want_to_visit"
            );
        }

        if (searchTerm) {
            params.set("q", searchTerm);
        }

        if (currentObjectType) {
            params.set("object_type", currentObjectType);
        }

        if (sortOrder) {
            params.set("ordering", sortOrder);
        }

        const query = params.toString();

        const data = await fetchJson(
            `/api/objects/${query ? `?${query}` : ""}`
        );

        objects = Array.isArray(data) ? data : (data.results || []);
    }

    // Сортировка объектов внутри коллекции
    if (currentSection === "collection") {
        if (sortOrder === "newest") {
            objects.sort((a, b) =>
                new Date(b.created_at) - new Date(a.created_at)
            );

        } else if (sortOrder === "oldest") {
            objects.sort((a, b) =>
                new Date(a.created_at) - new Date(b.created_at)
            );

        } else if (sortOrder === "title") {
            objects.sort((a, b) =>
                a.title.localeCompare(b.title, "ru")
            );
        }
    }

    renderObjects(objects);
}


// ==========================================
// 6. ОТОБРАЖЕНИЕ ОБЪЕКТОВ
// ==========================================

function getTypeName(type) {
    const names = {
        place: "Место",
        event: "Событие",
        activity: "Активность"
    };

    return names[type] || "Объект";
}


function formatDate(value) {
    if (!value) return "";

    return new Date(`${value}T00:00:00`).toLocaleDateString("ru-RU", {
        day: "numeric",
        month: "short",
        year: "numeric"
    });
}


function renderObjects(objects) {
    objectsCount.textContent = `${objects.length} объектов`;
    objectsGrid.innerHTML = "";

    if (objects.length === 0) {
        emptyState.hidden = false;

        const heading = emptyState.querySelector("h3");
        const description = emptyState.querySelector("p");

        heading.textContent = searchTerm
            ? "Ничего не найдено"
            : "Пока здесь пусто";

        description.textContent = searchTerm
            ? "Попробуй изменить поисковый запрос."
            : "Добавь интересное место, событие или активность.";

        return;
    }

    emptyState.hidden = true;

    objectsGrid.innerHTML = objects.map(object => {
        const typeName = getTypeName(object.object_type);
        const photos = object.photos || [];
        const categories = object.categories || [];

        const image = photos.length
            ? `<img src="${escapeHtml(photos[0].image)}"
                    alt="${escapeHtml(object.title)}">`
            : `<div class="object-placeholder">
                    <span>${escapeHtml(typeName)}</span>
               </div>`;

        // Тип объекта отображается сверху.
        // Внизу показываем только тематические категории.
        const duplicateTypeLabels = new Set([
            typeName.trim().toLocaleLowerCase("ru"),
            String(object.object_type || "").trim().toLocaleLowerCase("ru")
        ]);

        const tags = categories
            .filter(category => {
                const categoryName = String(category.name || "")
                    .trim()
                    .toLocaleLowerCase("ru");

                return categoryName && !duplicateTypeLabels.has(categoryName);
            })
            .map(category =>
                `<span class="object-tag">
                    ${escapeHtml(category.name)}
                 </span>`
            ).join("");

        let dates = "";

        if (object.object_type === "event") {
            const start = object.start_date;
            const end = object.end_date;

            if (start && end) {
                dates = start === end
                    ? formatDate(start)
                    : `${formatDate(start)} — ${formatDate(end)}`;

            } else if (start) {
                dates = `С ${formatDate(start)}`;

            } else if (end) {
                dates = `До ${formatDate(end)}`;
            }
        }

        const address = object.address
            ? `<div class="object-card-address">${escapeHtml(object.address)}</div>`
            : "";
        const statusLabel = object.status === "visited"
            ? '<span class="object-status visited-status">Посещено</span>'
            : '<span class="object-status planned-status">В планах</span>';
        const likesBadge = currentSection === "collection"
            ? `<span class="card-like-count" title="Лайки этой карточки">♥ ${Number(object.likes_count || 0)}</span>`
            : "";

        return `
            <article
                class="object-card"
                data-object-id="${object.id}"
                tabindex="0"
                role="button"
                aria-label="Открыть ${escapeHtml(object.title)}"
            >
                <div class="object-card-image">
                    ${image}
                    <span class="card-type-badge">${escapeHtml(typeName)}</span>
                    ${likesBadge}
                </div>

                <div class="object-card-content">
                    <div class="card-meta-row">${statusLabel}</div>
                    <h3>${escapeHtml(object.title)}</h3>
                    ${address}
                    ${object.description ? `<p class="object-card-description">${escapeHtml(object.description)}</p>` : ""}
                    ${tags ? `<div class="tag-list">${tags}</div>` : ""}
                    ${dates ? `<div class="object-date">${escapeHtml(dates)}</div>` : ""}
                    ${object.personal_rating ? `<div class="card-personal-rating" aria-label="Моя оценка: ${object.personal_rating} из 5">${"★".repeat(Number(object.personal_rating))}<span>${object.personal_rating}/5</span></div>` : ""}
                </div>
            </article>
        `;
    }).join("");

    // Открытие подробной карточки
    objectsGrid.querySelectorAll(".object-card").forEach(card => {
        const open = () => {
            const object = objects.find(
                item => Number(item.id) === Number(card.dataset.objectId)
            );

            if (object) {
                showObjectModal(object);
            }
        };

        card.addEventListener("click", open);

        card.addEventListener("keydown", event => {
            if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                open();
            }
        });
    });
}


// ==========================================
// 7. ПЕРЕКЛЮЧЕНИЕ РАЗДЕЛОВ
// ==========================================

const sectionConfig = {
    saved: {
        title: "Твоя лента мест и впечатлений",
        description: "Всё, что ты сохранила и уже успела открыть для себя."
    },

    visited: {
        title: "Посещённые",
        description: "Места и активности, которые ты уже попробовала."
    },

    archive: {
        title: "Архив",
        description: "Объекты, которые ты временно убрала из планов."
    },
    calendar: {
        title: "Календарь",
        description: "Мероприятия и запланированные посещения."
    },
    plans: {
        title: "Планы на день",
        description: "Собирай места в удобный маршрут на целый день."
    },
    inspiration: {
        title: "Идея на выходные",
        description: "Случайная идея из твоих сохранённых мест."
    },
    notifications: {
        title: "Уведомления",
        description: "Напоминания о событиях и планах."
    }
};


async function openSection(section) {
    currentSection = section;
    currentCollectionId = null;
    currentCollection = null;
    addExistingObjectsButton.hidden = true;
    document.getElementById("share-collection-button").hidden = true;

    const config = sectionConfig[section];
    document.getElementById("section-title").textContent = config.title;
    document.getElementById("section-description").textContent = config.description;
    updateNavigation();
    await refreshObjects();
}


async function openCollection(id) {
    currentSection = "collection";
    currentCollectionId = id;
    addExistingObjectsButton.hidden = false;

    updateNavigation();

    await refreshObjects();
}


function updateNavigation() {
    document.querySelectorAll(".nav-item, .notification-bell").forEach(button => {
        const isSection = button.dataset.section === currentSection;

        const isCollection =
            currentSection === "collection" &&
            Number(button.dataset.collectionId) === Number(currentCollectionId);

        button.classList.toggle(
            "active",
            isSection || isCollection
        );
    });
}


document.getElementById("top-navigation").addEventListener("click", event => {
    const button = event.target.closest("[data-section]");
    if (!button) return;
    const section = button.dataset.section;
    if (sectionConfig[section]) openSection(section);
});


// ==========================================
// 8. ПОИСК, ФИЛЬТРЫ И СОРТИРОВКА
// ==========================================

async function refreshObjects() {
    const featureViews = {
        calendar: "calendar-view",
        plans: "plans-view",
        inspiration: "inspiration-view",
        notifications: "notifications-view"
    };
    const featureMode = Boolean(featureViews[currentSection]);
    document.getElementById("objects-grid").hidden = featureMode;
    document.getElementById("empty-state").hidden = true;
    document.getElementById("home-inspiration").hidden = currentSection !== "saved";
    document.querySelector(".search-box").hidden = featureMode;
    document.querySelector(".toolbar").hidden = featureMode;
    document.getElementById("calendar-view").hidden = currentSection !== "calendar";
    document.getElementById("plans-view").hidden = currentSection !== "plans";
    document.getElementById("inspiration-view").hidden = currentSection !== "inspiration";
    document.getElementById("notifications-view").hidden = currentSection !== "notifications";
    document.getElementById("objects-count").hidden = featureMode;

    if (featureMode) {
        try {
            if (currentSection === "calendar") await loadCalendar();
            if (currentSection === "plans") await loadPlans();
            if (currentSection === "inspiration") await loadInspirationPool();
            if (currentSection === "notifications") await loadNotifications();
        } catch (error) {
            const featureTarget = currentSection === "calendar"
                ? document.getElementById("calendar-empty")
                : currentSection === "plans"
                    ? document.getElementById("plans-list")
                    : currentSection === "inspiration"
                        ? document.getElementById("generated-idea")
                        : document.getElementById("notifications-list");
            if (featureTarget) featureTarget.textContent = `Не удалось загрузить данные: ${error.message}`;
        }
        return;
    }

    try {
        await loadObjects();
        if (currentSection === "saved") await loadInspirationPool();

        if (currentSection === "collection" && currentCollection) {
            document.getElementById("section-title").textContent =
                currentCollection.title;
            document.getElementById("section-description").textContent =
                currentCollection.description || "Твоя коллекция.";
            updateCollectionShareAction(currentCollection);
        }

    } catch (error) {
        objectsGrid.innerHTML = "";
        emptyState.hidden = false;

        emptyState.querySelector("h3").textContent =
            "Не удалось загрузить данные";

        emptyState.querySelector("p").textContent =
            error.message;

        objectsCount.textContent = "Ошибка";
    }
}


document.getElementById("search-input")
    .addEventListener("input", event => {
        searchTerm = event.target.value.trim();

        clearTimeout(searchTimer);

        searchTimer = setTimeout(() => {
            refreshObjects();
        }, 300);
    });


document.querySelectorAll(".filter-button").forEach(button => {
    button.addEventListener("click", () => {
        document.querySelectorAll(".filter-button")
            .forEach(item => item.classList.remove("active"));

        button.classList.add("active");

        currentObjectType = button.dataset.type;

        refreshObjects();
    });
});


document.getElementById("sort-select")
    .addEventListener("change", event => {
        sortOrder = event.target.value;
        refreshObjects();
    });


// ==========================================
// 9. ЗАГРУЗКА ЛИЧНОГО ПРОСТРАНСТВА
// ==========================================

async function loadDashboard() {
    try {
        await Promise.all([
            loadCollections(),
            openSection("saved"),
            loadNotifications(true)
        ]);

    } catch (error) {
        emptyState.hidden = false;

        emptyState.querySelector("h3").textContent =
            "Не удалось загрузить данные";

        emptyState.querySelector("p").textContent =
            error.message;
    }
}


// ==========================================
// 10. ЗАПУСК ПРИ ОТКРЫТИИ САЙТА
// ==========================================

loadProfile();


// ==========================================
// 11. ПОДРОБНАЯ КАРТОЧКА ОБЪЕКТА
// ==========================================

const objectModal = document.getElementById("object-modal");
const modalGallery = document.getElementById("modal-gallery");
const modalActions = document.getElementById("modal-actions");

// Модальное окно управления принадлежностью объекта к коллекциям.
const objectCollectionsModal = document.getElementById("object-collections-modal");
const objectCollectionsList = document.getElementById("object-collections-list");
const objectCollectionsMessage = document.getElementById("object-collections-message");
const saveObjectCollectionsButton = document.getElementById("save-object-collections");
let objectCollectionsTarget = null;
let originalCollectionIds = new Set();

// Модальное окно массового добавления объектов в открытую коллекцию.
const addExistingObjectsModal = document.getElementById("add-existing-objects-modal");
const addExistingObjectsList = document.getElementById("add-existing-objects-list");
const addExistingObjectsMessage = document.getElementById("add-existing-objects-message");
const confirmAddExistingObjectsButton = document.getElementById("confirm-add-existing-objects");
const addExistingObjectsButton = document.getElementById("add-existing-objects-button");


function closeObjectCollectionsModal() {
    objectCollectionsModal.hidden = true;
    document.body.style.overflow = objectModal.hidden ? "" : "hidden";
}


function closeAddExistingObjectsModal() {
    addExistingObjectsModal.hidden = true;
    document.body.style.overflow = "";
}


function getArrayResponse(data) {
    return Array.isArray(data) ? data : (data.results || []);
}


async function openObjectCollectionsModal(object) {
    if (object.archived_at || object.status !== "want_to_visit") {
        alert("В коллекции можно добавлять только активные сохранённые объекты.");
        return;
    }

    objectCollectionsTarget = object;
    originalCollectionIds = new Set();
    objectCollectionsList.innerHTML = '<p class="collection-choice-empty">Загружаем коллекции...</p>';
    showMessage(objectCollectionsMessage, "");
    saveObjectCollectionsButton.disabled = false;
    objectCollectionsModal.hidden = false;
    document.body.style.overflow = "hidden";

    try {
        const collections = getArrayResponse(await fetchJson("/api/collections/"));

        if (!collections.length) {
            objectCollectionsList.innerHTML = `
                <div class="collection-choice-empty">
                    <p>У тебя пока нет коллекций.</p>
                    <p>Сначала создай коллекцию в боковом меню.</p>
                </div>`;
            saveObjectCollectionsButton.disabled = true;
            return;
        }

        const details = await Promise.all(collections.map(async collection => ({
            collection,
            detail: await fetchJson(`/api/collections/${collection.id}/`)
        })));

        details.forEach(({ collection, detail }) => {
            const contains = (detail.objects || []).some(
                membership => Number(membership.saved_object?.id) === Number(object.id)
            );
            if (contains) originalCollectionIds.add(Number(collection.id));
        });

        objectCollectionsList.innerHTML = details.map(({ collection }) => `
            <label class="collection-choice">
                <input type="checkbox" data-collection-id="${collection.id}"
                       ${originalCollectionIds.has(Number(collection.id)) ? "checked" : ""}>
                <span class="collection-choice-text">
                    <strong>${escapeHtml(collection.title)}</strong>
                    <small>${escapeHtml(collection.description || "Без описания")}</small>
                </span>
            </label>
        `).join("");
    } catch (error) {
        objectCollectionsList.innerHTML = "";
        showMessage(objectCollectionsMessage, error.message);
        saveObjectCollectionsButton.disabled = true;
    }
}


document.getElementById("close-object-collections")
    .addEventListener("click", closeObjectCollectionsModal);
document.getElementById("cancel-object-collections")
    .addEventListener("click", closeObjectCollectionsModal);
objectCollectionsModal.addEventListener("click", event => {
    if (event.target === objectCollectionsModal) closeObjectCollectionsModal();
});


saveObjectCollectionsButton.addEventListener("click", async () => {
    if (!objectCollectionsTarget) return;

    const selectedIds = new Set(
        [...objectCollectionsList.querySelectorAll("input[data-collection-id]:checked")]
            .map(input => Number(input.dataset.collectionId))
    );
    const toAdd = [...selectedIds].filter(id => !originalCollectionIds.has(id));
    const toRemove = [...originalCollectionIds].filter(id => !selectedIds.has(id));

    saveObjectCollectionsButton.disabled = true;
    saveObjectCollectionsButton.textContent = "Сохраняем...";

    try {
        for (const collectionId of toAdd) {
            await postJson(`/api/collections/${collectionId}/objects/`, {
                saved_object_id: objectCollectionsTarget.id
            });
        }
        for (const collectionId of toRemove) {
            await deleteJson(`/api/collections/${collectionId}/objects/${objectCollectionsTarget.id}/`);
        }

        closeObjectCollectionsModal();
        await loadCollections();
        if (currentSection === "collection") await refreshObjects();
    } catch (error) {
        showMessage(objectCollectionsMessage, error.message);
    } finally {
        saveObjectCollectionsButton.disabled = false;
        saveObjectCollectionsButton.textContent = "Сохранить";
    }
});


async function openAddExistingObjectsModal() {
    if (currentSection !== "collection" || !currentCollectionId) return;

    addExistingObjectsModal.hidden = false;
    document.body.style.overflow = "hidden";
    addExistingObjectsList.innerHTML = '<p class="collection-choice-empty">Загружаем сохранённые объекты...</p>';
    showMessage(addExistingObjectsMessage, "");
    confirmAddExistingObjectsButton.disabled = false;

    try {
        const [collection, objectsData] = await Promise.all([
            fetchJson(`/api/collections/${currentCollectionId}/`),
            fetchJson("/api/objects/?archived=false&status=want_to_visit&ordering=newest")
        ]);
        const existingIds = new Set((collection.objects || []).map(
            membership => Number(membership.saved_object?.id)
        ));
        const available = getArrayResponse(objectsData).filter(
            object => !existingIds.has(Number(object.id))
        );

        if (!available.length) {
            addExistingObjectsList.innerHTML = `
                <div class="collection-choice-empty">
                    <p>Все активные сохранённые объекты уже находятся в этой коллекции.</p>
                    <p>Новые объекты можно добавить через кнопку «Добавить объект» — они попадут в эту коллекцию автоматически.</p>
                </div>`;
            confirmAddExistingObjectsButton.disabled = true;
            return;
        }

        addExistingObjectsList.innerHTML = available.map(object => `
            <label class="collection-choice">
                <input type="checkbox" data-object-id="${object.id}">
                <span class="collection-choice-text">
                    <strong>${escapeHtml(object.title)}</strong>
                    <small>${escapeHtml(getTypeName(object.object_type))}${object.address ? ` · ${escapeHtml(object.address)}` : ""}</small>
                </span>
            </label>
        `).join("");
    } catch (error) {
        addExistingObjectsList.innerHTML = "";
        showMessage(addExistingObjectsMessage, error.message);
        confirmAddExistingObjectsButton.disabled = true;
    }
}


addExistingObjectsButton.addEventListener("click", openAddExistingObjectsModal);
document.getElementById("close-add-existing-objects")
    .addEventListener("click", closeAddExistingObjectsModal);
document.getElementById("cancel-add-existing-objects")
    .addEventListener("click", closeAddExistingObjectsModal);
addExistingObjectsModal.addEventListener("click", event => {
    if (event.target === addExistingObjectsModal) closeAddExistingObjectsModal();
});


confirmAddExistingObjectsButton.addEventListener("click", async () => {
    if (!currentCollectionId) return;

    const selectedIds = [
        ...addExistingObjectsList.querySelectorAll("input[data-object-id]:checked")
    ].map(input => Number(input.dataset.objectId));

    if (!selectedIds.length) {
        showMessage(addExistingObjectsMessage, "Выбери хотя бы один объект.");
        return;
    }

    confirmAddExistingObjectsButton.disabled = true;
    confirmAddExistingObjectsButton.textContent = "Добавляем...";

    try {
        for (const objectId of selectedIds) {
            await postJson(`/api/collections/${currentCollectionId}/objects/`, {
                saved_object_id: objectId
            });
        }
        closeAddExistingObjectsModal();
        await loadCollections();
        await refreshObjects();
    } catch (error) {
        showMessage(addExistingObjectsMessage, error.message);
    } finally {
        confirmAddExistingObjectsButton.disabled = false;
        confirmAddExistingObjectsButton.textContent = "Добавить выбранные";
    }
});



function createModalAction(label, className, handler) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = className;
    button.textContent = label;
    button.addEventListener("click", handler);
    modalActions.appendChild(button);
}


function renderModalActions(object) {
    modalActions.innerHTML = "";

    if (!object.archived_at && object.status === "want_to_visit") {
        createModalAction(
            "Добавить в коллекции",
            "secondary-button modal-action-button",
            () => openObjectCollectionsModal(object)
        );
    }

    if (currentSection === "collection" && currentCollectionId) {
        createModalAction(
            "Убрать из этой коллекции",
            "secondary-button modal-action-button",
            () => removeObjectFromCurrentCollection(object)
        );
    }

    if (object.archived_at) {
        createModalAction(
            "Восстановить из архива",
            "primary-button modal-action-button",
            () => restoreObject(object)
        );
    } else if (object.status === "visited") {
        createModalAction(
            "Изменить оценку",
            "secondary-button modal-action-button",
            () => openVisitRatingModal(object)
        );
        createModalAction(
            "Вернуть в сохранённые",
            "primary-button modal-action-button",
            () => updateObjectStatus(object, "want_to_visit")
        );
    } else {
        createModalAction(
            "Отметить посещённым",
            "primary-button modal-action-button",
            () => updateObjectStatus(object, "visited")
        );

        createModalAction(
            "В архив",
            "secondary-button modal-action-button",
            () => archiveObject(object)
        );
    }

    createModalAction(
        "Удалить навсегда",
        "danger-button modal-action-button",
        () => permanentlyDeleteObject(object)
    );
}


async function removeObjectFromCurrentCollection(object) {
    if (!currentCollectionId) return;

    const confirmed = window.confirm(
        `Убрать «${object.title}» только из этой коллекции? В общем списке сохранённых объект останется.`
    );
    if (!confirmed) return;

    try {
        await deleteJson(`/api/collections/${currentCollectionId}/objects/${object.id}/`);
        closeObjectModal();
        await refreshObjects();
        await loadCollections();
    } catch (error) {
        alert(error.message);
    }
}


async function updateObjectStatus(object, newStatus) {
    if (newStatus === "visited") {
        openVisitRatingModal(object);
        return;
    }
    try {
        await patchJson(`/api/objects/${object.id}/`, {
            status: newStatus,
            personal_rating: null,
            visited_at: null
        });
        closeObjectModal();
        await refreshObjects();
    } catch (error) {
        alert(error.message);
    }
}


async function archiveObject(object) {
    try {
        await postJson(`/api/objects/${object.id}/archive/`, {});
        closeObjectModal();
        await refreshObjects();
    } catch (error) {
        alert(error.message);
    }
}


async function restoreObject(object) {
    try {
        await postJson(`/api/objects/${object.id}/restore/`, {});
        closeObjectModal();
        await refreshObjects();
    } catch (error) {
        alert(error.message);
    }
}


async function permanentlyDeleteObject(object) {
    const confirmed = window.confirm(
        `Удалить «${object.title}» навсегда? Это действие нельзя отменить.`
    );

    if (!confirmed) return;

    try {
        await deleteJson(`/api/objects/${object.id}/`);
        closeObjectModal();
        await refreshObjects();
        await loadCollections();
    } catch (error) {
        alert(error.message);
    }
}


function showObjectModal(object) {
    const photos = object.photos || [];

    document.getElementById("modal-type").textContent =
        getTypeName(object.object_type);

    document.getElementById("modal-title").textContent =
        object.title;

    document.getElementById("modal-description").textContent =
        object.description || "";

    modalGallery.innerHTML = photos.length
        ? `
            <img class="modal-main-image"
                 src="${escapeHtml(photos[0].image)}"
                 alt="${escapeHtml(object.title)}">

            ${photos.length > 1 ? `
                <div class="modal-gallery-thumbs">
                    ${photos.map(photo => `
                        <img src="${escapeHtml(photo.image)}"
                             alt="Фотография ${escapeHtml(object.title)}">
                    `).join("")}
                </div>
            ` : ""}
        `
        : `
            <div class="object-placeholder modal-main-image">
                <span>${escapeHtml(getTypeName(object.object_type))}</span>
            </div>
        `;

    const categories = object.categories || [];

    document.getElementById("modal-categories").innerHTML =
        categories.map(category => `
            <span class="object-tag">
                ${escapeHtml(category.name)}
            </span>
        `).join("");

    const fields = [
        ["Адрес", object.address],
        ["Стоимость", object.cost],
        ["Продолжительность", object.duration],
        ["Дата начала", formatDate(object.start_date)],
        ["Дата окончания", formatDate(object.end_date)],
        ["Планируемое посещение", formatDate(object.planned_visit_date)],
        ["Дата посещения", formatDate(object.visited_at)],
        ["Моя оценка", object.personal_rating ? `${object.personal_rating} из 5 ★` : ""],
        ["Комментарий", object.comment]
    ];

    const details = fields
        .filter(([, value]) => value)
        .map(([label, value]) => `
            <div class="detail-item">
                <span>${label}</span>
                <strong>${escapeHtml(value)}</strong>
            </div>
        `);

    if (object.source_url) {
        details.push(`
            <div class="detail-item">
                <span>Источник информации</span>
                <strong>
                    <a href="${escapeHtml(object.source_url)}"
                       target="_blank"
                       rel="noopener noreferrer">
                       Открыть источник
                    </a>
                </strong>
            </div>
        `);
    }

    document.getElementById("modal-details").innerHTML =
        details.join("");

    const membership = (currentCollection?.objects || []).find(
        item => Number(item.saved_object?.id) === Number(object.id)
    );
    const likesBox = document.getElementById("modal-likes");
    if (membership && (membership.likes || []).length) {
        const names = membership.likes.map(like => escapeHtml(like.user_name));
        likesBox.innerHTML = `
            <strong>Понравилось ${membership.likes_count ?? names.length} пользователям</strong>
            <div class="like-name-list">${names.map(name => `<span>${name}</span>`).join("")}</div>
        `;
        likesBox.hidden = false;
    } else {
        likesBox.innerHTML = "";
        likesBox.hidden = true;
    }

    renderModalActions(object);

    objectModal.hidden = false;
    document.body.style.overflow = "hidden";
}


function closeObjectModal() {
    objectModal.hidden = true;
    document.body.style.overflow = "";
}


document.getElementById("close-object-modal")
    .addEventListener("click", closeObjectModal);


objectModal.addEventListener("click", event => {
    if (event.target === objectModal) {
        closeObjectModal();
    }
});


document.addEventListener("keydown", event => {
    if (event.key === "Escape") {
        closeObjectModal();
        closeAddObjectModal();
        closeCollectionModal();
        closeObjectCollectionsModal();
        closeAddExistingObjectsModal();
    }
});


// ==========================================
// 12. ДОБАВЛЕНИЕ НОВОГО ОБЪЕКТА
// ==========================================

const addObjectModal = document.getElementById("add-object-modal");
const objectForm = document.getElementById("object-form");
const objectFormMessage = document.getElementById("object-form-message");
const saveObjectButton = document.getElementById("save-object-button");


function closeAddObjectModal() {
    addObjectModal.hidden = true;
    document.body.style.overflow = "";
}


document.getElementById("open-add-object")
    .addEventListener("click", () => {
        objectForm.reset();
        showMessage(objectFormMessage, "");

        document.getElementById("event-date-fields").hidden = true;
        document.getElementById("planned-visit-date-group").hidden = false;

        addObjectModal.hidden = false;
        document.body.style.overflow = "hidden";
    });


document.getElementById("close-add-object")
    .addEventListener("click", closeAddObjectModal);


addObjectModal.addEventListener("click", event => {
    if (event.target === addObjectModal) {
        closeAddObjectModal();
    }
});


// Даты показываем только для событий.
document.getElementById("new-object-type")
    .addEventListener("change", event => {
        const isEvent = event.target.value === "event";
        document.getElementById("event-date-fields").hidden = !isEvent;
        document.getElementById("planned-visit-date-group").hidden = isEvent;
        if (isEvent) {
            document.getElementById("new-object-planned-date").value = "";
        } else {
            document.getElementById("new-object-start").value = "";
            document.getElementById("new-object-end").value = "";
        }
    });


// Сохранение нового объекта.
objectForm.addEventListener("submit", async event => {
    event.preventDefault();

    saveObjectButton.disabled = true;
    saveObjectButton.textContent = "Сохраняем...";

    try {
        const formData = new FormData(objectForm);

        // Не отправляем пустые необязательные значения.
        for (const [key, value] of [...formData.entries()]) {
            if (typeof value === "string" && !value.trim()) {
                formData.delete(key);
            }

            if (value instanceof File && !value.name) {
                formData.delete(key);
            }
        }

        const csrfToken = await getCsrfToken();

        const response = await fetch("/api/objects/", {
            method: "POST",
            credentials: "same-origin",
            headers: {
                "X-CSRFToken": csrfToken
            },
            body: formData
        });

        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            const errorText = Object.entries(data)
                .map(([field, messages]) => {
                    const text = Array.isArray(messages)
                        ? messages.join(" ")
                        : String(messages);

                    return `${field}: ${text}`;
                })
                .join("\n");

            throw new Error(
                errorText || "Не удалось сохранить объект."
            );
        }

        // Если объект создаётся внутри коллекции,
        // автоматически добавляем его в эту коллекцию.
        if (currentSection === "collection" && currentCollectionId) {
            await postJson(
                `/api/collections/${currentCollectionId}/objects/`,
                { saved_object_id: data.id }
            );
        }

        closeAddObjectModal();
        objectForm.reset();

        await refreshObjects();

        await loadCollections();

    } catch (error) {
        showMessage(objectFormMessage, error.message);

    } finally {
        saveObjectButton.disabled = false;
        saveObjectButton.textContent = "Сохранить объект";
    }
});

// ==========================================
// 13. ОЦЕНКА ПОСЕЩЕНИЯ
// ==========================================

const visitRatingModal = document.getElementById("visit-rating-modal");
const visitRatingStars = document.getElementById("visit-rating-stars");
const saveVisitRatingButton = document.getElementById("save-visit-rating");

function setVisitRating(value) {
    currentVisitRating = Number(value);
    visitRatingStars.querySelectorAll("button").forEach(button => {
        const active = Number(button.dataset.rating) <= currentVisitRating;
        button.classList.toggle("active", active);
    });
    const labels = ["", "Совсем не понравилось", "Не очень", "Нормально", "Понравилось", "В восторге!"];
    document.getElementById("visit-rating-label").textContent = labels[currentVisitRating];
    saveVisitRatingButton.disabled = false;
}

function openVisitRatingModal(object) {
    currentVisitObject = object;
    currentVisitRating = object.personal_rating || null;
    document.getElementById("visit-rating-object-title").textContent = object.title;
    const today = new Date();
    const isoToday = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
    document.getElementById("visited-date").value = object.visited_at || isoToday;
    visitRatingStars.querySelectorAll("button").forEach(button => button.classList.remove("active"));
    if (currentVisitRating) setVisitRating(currentVisitRating);
    else {
        document.getElementById("visit-rating-label").textContent = "Выбери оценку";
        saveVisitRatingButton.disabled = true;
    }
    showMessage(document.getElementById("visit-rating-message"), "");
    objectModal.hidden = true;
    visitRatingModal.hidden = false;
    document.body.style.overflow = "hidden";
}

function closeVisitRatingModal() {
    visitRatingModal.hidden = true;
    document.body.style.overflow = objectModal.hidden ? "" : "hidden";
}

visitRatingStars.addEventListener("click", event => {
    const button = event.target.closest("button[data-rating]");
    if (button) setVisitRating(button.dataset.rating);
});

document.getElementById("close-visit-rating").addEventListener("click", closeVisitRatingModal);
visitRatingModal.addEventListener("click", event => {
    if (event.target === visitRatingModal) closeVisitRatingModal();
});

saveVisitRatingButton.addEventListener("click", async () => {
    if (!currentVisitObject || !currentVisitRating) return;
    saveVisitRatingButton.disabled = true;
    saveVisitRatingButton.textContent = "Сохраняем...";
    try {
        await patchJson(`/api/objects/${currentVisitObject.id}/`, {
            status: "visited",
            personal_rating: currentVisitRating,
            visited_at: document.getElementById("visited-date").value || null
        });
        closeVisitRatingModal();
        closeObjectModal();
        await refreshObjects();
        await loadNotifications(true);
    } catch (error) {
        showMessage(document.getElementById("visit-rating-message"), error.message);
    } finally {
        saveVisitRatingButton.textContent = "Сохранить посещение";
        saveVisitRatingButton.disabled = !currentVisitRating;
    }
});


// ==========================================
// 14. ОБЩИЙ ДОСТУП И ЛАЙКИ ОТДЕЛЬНЫХ ОБЪЕКТОВ
// ==========================================

const sharedCollectionSection = document.getElementById("shared-collection-section");
let sharedCollectionData = null;

async function loadSharedCollection() {
    sharedCollectionSection.hidden = false;
    try {
        const collection = await fetchJson(`/api/shared/${sharedToken}/`);
        sharedCollectionData = collection;
        document.getElementById("shared-collection-title").textContent = collection.title;
        document.getElementById("shared-collection-description").textContent = collection.description || "Подборка интересных мест и событий.";
        document.getElementById("shared-collection-owner").textContent = `Автор: ${collection.owner_name}`;
        document.getElementById("shared-collection-count").textContent = `${(collection.objects || []).length} объектов`;
        document.getElementById("shared-auth-prompt").hidden = Boolean(currentUser);
        renderSharedCollectionObjects(collection);
    } catch (error) {
        document.getElementById("shared-collection-title").textContent = "Коллекция недоступна";
        document.getElementById("shared-collection-description").textContent = "Возможно, владелец закрыл доступ или ссылка устарела.";
        document.getElementById("shared-collection-owner").textContent = "";
        document.getElementById("shared-collection-count").textContent = "";
        document.getElementById("shared-objects-grid").innerHTML = "";
        showMessage(document.getElementById("shared-collection-message"), error.message);
    }
}

function renderSharedCollectionObjects(collection) {
    const grid = document.getElementById("shared-objects-grid");
    const entries = collection.objects || [];
    const isOwner = currentUser && Number(currentUser.id) === Number(collection.owner_id);
    if (!entries.length) {
        grid.innerHTML = '<div class="empty-state"><h3>В этой коллекции пока нет объектов</h3><p>Владелец ещё не добавил сюда места или события.</p></div>';
        return;
    }
    grid.innerHTML = entries.map(entry => {
        const object = entry.saved_object;
        const photo = object.photos?.[0]?.image;
        const image = photo
            ? `<img src="${escapeHtml(photo)}" alt="${escapeHtml(object.title)}">`
            : `<div class="object-placeholder"><span>${escapeHtml(getTypeName(object.object_type))}</span></div>`;
        const names = (entry.likes || []).map(like => `<span>${escapeHtml(like.user_name)}</span>`).join("");
        const canLike = currentUser && !isOwner;
        return `
            <article class="object-card shared-object-card" data-shared-object-id="${object.id}">
                <div class="object-card-image">${image}</div>
                <div class="object-card-content">
                    <span class="object-type">${escapeHtml(getTypeName(object.object_type))}</span>
                    <h3>${escapeHtml(object.title)}</h3>
                    ${object.address ? `<p class="shared-object-address">${escapeHtml(object.address)}</p>` : ""}
                    <p>${escapeHtml(object.description || "")}</p>
                    <div class="shared-likes-row">
                        ${canLike ? `<button type="button" class="like-button ${entry.liked_by_me ? "liked" : ""}" data-like-object="${object.id}" aria-pressed="${entry.liked_by_me ? "true" : "false"}">${entry.liked_by_me ? "♥ Понравилось" : "♡ Нравится"} · ${entry.likes_count || 0}</button>` : `<span class="like-count">♥ ${entry.likes_count || 0}</span>`}
                    </div>
                    ${names ? `<div class="like-name-list">${names}</div>` : ""}
                </div>
            </article>
        `;
    }).join("");

    grid.querySelectorAll("button[data-like-object]").forEach(button => {
        button.addEventListener("click", async event => {
            event.stopPropagation();
            const objectId = button.dataset.likeObject;
            button.disabled = true;
            try {
                if (button.getAttribute("aria-pressed") === "true") {
                    await deleteJson(`/api/shared/${sharedToken}/objects/${objectId}/like/`);
                } else {
                    await postJson(`/api/shared/${sharedToken}/objects/${objectId}/like/`, {});
                }
                await loadSharedCollection();
            } catch (error) {
                alert(error.message);
                button.disabled = false;
            }
        });
    });
}

document.getElementById("show-auth-for-like").addEventListener("click", () => {
    authSection.hidden = false;
    authSection.scrollIntoView({ behavior: "smooth", block: "start" });
    document.getElementById("email").focus();
});


// ==========================================
// 15. ПУБЛИЧНАЯ ССЫЛКА НА СВОЮ КОЛЛЕКЦИЮ
// ==========================================

const shareCollectionButton = document.getElementById("share-collection-button");
const shareLinkModal = document.getElementById("share-link-modal");

function updateCollectionShareAction(collection) {
    shareCollectionButton.hidden = currentSection !== "collection" || !collection;
    if (!collection) return;
    shareCollectionButton.textContent = collection.is_shared ? "Ссылка на коллекцию" : "Поделиться коллекцией";
}

function openShareLinkModal(url) {
    document.getElementById("share-link-input").value = url;
    document.getElementById("disable-share-link").hidden = false;
    showMessage(document.getElementById("share-link-message"), "");
    shareLinkModal.hidden = false;
    document.body.style.overflow = "hidden";
}

async function enableCollectionSharing() {
    if (!currentCollectionId) return;
    try {
        const result = await postJson(`/api/collections/${currentCollectionId}/share/`, {});
        currentCollection.is_shared = true;
        updateCollectionShareAction(currentCollection);
        openShareLinkModal(result.share_url);
    } catch (error) {
        alert(error.message);
    }
}

shareCollectionButton.addEventListener("click", async () => {
    if (!currentCollectionId) return;
    if (currentCollection?.is_shared) {
        // Повторный POST возвращает ту же постоянную ссылку и включает доступ.
        await enableCollectionSharing();
    } else {
        await enableCollectionSharing();
    }
});

function closeShareLinkModal() {
    shareLinkModal.hidden = true;
    document.body.style.overflow = "";
}

document.getElementById("close-share-link").addEventListener("click", closeShareLinkModal);
document.getElementById("close-share-link-button").addEventListener("click", closeShareLinkModal);
shareLinkModal.addEventListener("click", event => {
    if (event.target === shareLinkModal) closeShareLinkModal();
});

document.getElementById("copy-share-link").addEventListener("click", async () => {
    const input = document.getElementById("share-link-input");
    try {
        if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(input.value);
        else {
            input.select();
            document.execCommand("copy");
        }
        showMessage(document.getElementById("share-link-message"), "Ссылка скопирована.", true);
    } catch (error) {
        input.select();
        showMessage(document.getElementById("share-link-message"), "Выдели ссылку и скопируй её вручную.");
    }
});

document.getElementById("disable-share-link").addEventListener("click", async () => {
    if (!currentCollectionId) return;
    try {
        await deleteJson(`/api/collections/${currentCollectionId}/share/`);
        if (currentCollection) currentCollection.is_shared = false;
        updateCollectionShareAction(currentCollection);
        closeShareLinkModal();
    } catch (error) {
        showMessage(document.getElementById("share-link-message"), error.message);
    }
});


// ==========================================
// 16. КАЛЕНДАРЬ
// ==========================================

function monthKey(date) {
    return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`;
}

async function openObjectById(objectId) {
    try {
        const object = await fetchJson(`/api/objects/${objectId}/`);
        showObjectModal(object);
    } catch (error) {
        alert(error.message);
    }
}

async function loadCalendar() {
    const key = monthKey(calendarDate);
    const response = await fetchJson(`/api/calendar/?month=${key}`);
    const title = calendarDate.toLocaleDateString("ru-RU", { month: "long", year: "numeric" });
    document.getElementById("calendar-month-title").textContent = title.charAt(0).toUpperCase() + title.slice(1);
    const grid = document.getElementById("calendar-grid");
    const firstWeekday = (new Date(calendarDate.getFullYear(), calendarDate.getMonth(), 1).getDay() + 6) % 7;
    const daysInMonth = new Date(calendarDate.getFullYear(), calendarDate.getMonth() + 1, 0).getDate();
    const cellCount = Math.ceil((firstWeekday + daysInMonth) / 7) * 7;
    const items = response.items || [];
    const today = new Date();
    const todayKey = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;

    grid.innerHTML = Array.from({ length: cellCount }, (_, index) => {
        const day = index - firstWeekday + 1;
        if (day < 1 || day > daysInMonth) return '<div class="calendar-day outside"></div>';
        const dateKey = `${key}-${String(day).padStart(2, "0")}`;
        const dayItems = items.filter(item => item.start_date <= dateKey && item.end_date >= dateKey);
        return `
            <div class="calendar-day ${dateKey === todayKey ? "today" : ""}">
                <span class="calendar-day-number">${day}</span>
                <div class="calendar-day-items">
                    ${dayItems.slice(0, 3).map(item => `<button type="button" class="calendar-item ${item.object_type}" ${item.kind === "plan" ? `data-calendar-plan="${item.plan_id}"` : `data-calendar-object="${item.id}"`} title="${escapeHtml(item.title)}">${item.kind === "plan" ? "↗ " : ""}${escapeHtml(item.title)}</button>`).join("")}
                    ${dayItems.length > 3 ? `<span class="calendar-more">+${dayItems.length - 3} ещё</span>` : ""}
                </div>
            </div>
        `;
    }).join("");
    document.getElementById("calendar-empty").hidden = items.length > 0;
    grid.querySelectorAll("[data-calendar-object]").forEach(button => {
        button.addEventListener("click", () => openObjectById(button.dataset.calendarObject));
    });
    grid.querySelectorAll("[data-calendar-plan]").forEach(button => {
        button.addEventListener("click", async () => {
            await openSection("plans");
            await openDayPlan(button.dataset.calendarPlan);
        });
    });
}

document.getElementById("calendar-prev").addEventListener("click", () => {
    calendarDate = new Date(calendarDate.getFullYear(), calendarDate.getMonth() - 1, 1);
    loadCalendar().catch(error => alert(error.message));
});
document.getElementById("calendar-next").addEventListener("click", () => {
    calendarDate = new Date(calendarDate.getFullYear(), calendarDate.getMonth() + 1, 1);
    loadCalendar().catch(error => alert(error.message));
});


// ==========================================
// 17. ПЛАНЫ НА ДЕНЬ
// ==========================================

const dayPlanModal = document.getElementById("day-plan-modal");
const dayPlanForm = document.getElementById("day-plan-form");
let activeDayPlan = null;

function closeDayPlanModal() {
    dayPlanModal.hidden = true;
    document.body.style.overflow = "";
}

document.getElementById("create-day-plan-button").addEventListener("click", () => {
    dayPlanForm.reset();
    const today = new Date();
    document.getElementById("day-plan-date").value = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
    showMessage(document.getElementById("day-plan-form-message"), "");
    dayPlanModal.hidden = false;
    document.body.style.overflow = "hidden";
});
document.getElementById("close-day-plan-modal").addEventListener("click", closeDayPlanModal);
dayPlanModal.addEventListener("click", event => {
    if (event.target === dayPlanModal) closeDayPlanModal();
});

dayPlanForm.addEventListener("submit", async event => {
    event.preventDefault();
    const button = document.getElementById("save-day-plan");
    button.disabled = true;
    try {
        const plan = await postJson("/api/plans/", {
            title: document.getElementById("day-plan-title").value.trim(),
            plan_date: document.getElementById("day-plan-date").value,
            description: document.getElementById("day-plan-description").value.trim()
        });
        closeDayPlanModal();
        await loadPlans();
        await openDayPlan(plan.id);
    } catch (error) {
        showMessage(document.getElementById("day-plan-form-message"), error.message);
    } finally {
        button.disabled = false;
    }
});

async function loadPlans() {
    const plans = await fetchJson("/api/plans/");
    const list = document.getElementById("plans-list");
    const values = Array.isArray(plans) ? plans : (plans.results || []);
    list.innerHTML = values.length ? values.map(plan => `
        <button type="button" class="plan-card" data-plan-id="${plan.id}">
            <span class="plan-card-date">${formatDate(plan.plan_date)}</span>
            <strong>${escapeHtml(plan.title)}</strong>
            <span>${plan.items_count || 0} точек маршрута</span>
            <span class="plan-card-arrow">→</span>
        </button>
    `).join("") : '<div class="empty-state"><h3>Планов пока нет</h3><p>Создай первый маршрут на день — например, для ближайшей субботы.</p></div>';
    list.querySelectorAll("[data-plan-id]").forEach(button => {
        button.addEventListener("click", () => openDayPlan(button.dataset.planId));
    });
}

async function openDayPlan(planId) {
    activeDayPlan = await fetchJson(`/api/plans/${planId}/`);
    const detail = document.getElementById("plan-detail");
    const items = activeDayPlan.items || [];
    const existingIds = new Set(items.map(item => Number(item.saved_object.id)));
    const candidatesData = await fetchJson("/api/objects/?archived=false&status=want_to_visit&ordering=newest");
    cachedPlanObjects = Array.isArray(candidatesData) ? candidatesData : (candidatesData.results || []);
    const candidates = cachedPlanObjects.filter(item => !existingIds.has(Number(item.id)));
    detail.innerHTML = `
        <div class="plan-detail-heading">
            <div><span class="plan-card-date">${formatDate(activeDayPlan.plan_date)}</span><h3>${escapeHtml(activeDayPlan.title)}</h3><p>${escapeHtml(activeDayPlan.description || "Маршрут на день")}</p></div>
            <div class="plan-detail-heading-actions">
                <button type="button" class="text-button danger-text-button" id="delete-day-plan">Удалить план</button>
                <button type="button" class="text-button" id="close-plan-detail">Свернуть</button>
            </div>
        </div>
        <ol class="itinerary-list">
            ${items.length ? items.map((item, index) => `
                <li class="itinerary-item" data-plan-item="${item.id}">
                    <span class="itinerary-index">${index + 1}</span>
                    <div class="itinerary-main">
                        <strong>${escapeHtml(item.saved_object.title)}</strong>
                        <span>${escapeHtml(item.saved_object.address || getTypeName(item.saved_object.object_type))}</span>
                    </div>
                    <div class="itinerary-schedule">
                        <input type="time" class="itinerary-time" aria-label="Время посещения" value="${item.scheduled_time || ""}" data-item-time="${item.id}">
                        <input type="text" class="itinerary-note" aria-label="Заметка к месту" maxlength="500" placeholder="Заметка" value="${escapeHtml(item.note || "")}" data-item-note="${item.id}">
                    </div>
                    <div class="itinerary-actions">
                        <button type="button" data-move-item="${item.id}" data-direction="-1" ${index === 0 ? "disabled" : ""} aria-label="Переместить выше">↑</button>
                        <button type="button" data-move-item="${item.id}" data-direction="1" ${index === items.length - 1 ? "disabled" : ""} aria-label="Переместить ниже">↓</button>
                        <button type="button" data-remove-item="${item.id}" aria-label="Удалить из маршрута">×</button>
                    </div>
                </li>
            `).join("") : '<li class="itinerary-empty">Добавь места из своих сохранённых идей.</li>'}
        </ol>
        <div class="plan-add-item">
            <label for="plan-object-select">Добавить место или событие</label>
            <div class="plan-add-controls">
                <select id="plan-object-select"><option value="">Выбери объект...</option>${candidates.map(item => `<option value="${item.id}">${escapeHtml(item.title)}</option>`).join("")}</select>
                <input type="time" id="plan-object-time" aria-label="Время посещения">
                <button type="button" class="primary-button" id="add-object-to-plan" ${candidates.length ? "" : "disabled"}>Добавить</button>
            </div>
            ${candidates.length ? "" : '<small>Все сохранённые объекты уже добавлены в этот план или список пока пуст.</small>'}
        </div>
    `;
    detail.hidden = false;
    document.getElementById("close-plan-detail").addEventListener("click", () => { detail.hidden = true; });
    document.getElementById("delete-day-plan").addEventListener("click", async () => {
        if (!window.confirm(`Удалить план «${activeDayPlan.title}»? Его пункты тоже будут удалены.`)) return;
        try {
            await deleteJson(`/api/plans/${planId}/`);
            detail.hidden = true;
            await loadPlans();
            await loadCalendar();
        } catch (error) { alert(error.message); }
    });
    document.getElementById("add-object-to-plan").addEventListener("click", async () => {
        const objectId = document.getElementById("plan-object-select").value;
        if (!objectId) return;
        try {
            await postJson(`/api/plans/${planId}/items/`, {
                saved_object_id: Number(objectId),
                scheduled_time: document.getElementById("plan-object-time").value || null
            });
            await openDayPlan(planId);
            await loadPlans();
        } catch (error) { alert(error.message); }
    });
    detail.querySelectorAll("[data-item-time]").forEach(input => {
        input.addEventListener("change", async () => {
            try { await patchJson(`/api/plans/${planId}/items/${input.dataset.itemTime}/`, { scheduled_time: input.value || null }); }
            catch (error) { alert(error.message); }
        });
    });
    detail.querySelectorAll("[data-item-note]").forEach(input => {
        input.addEventListener("change", async () => {
            try { await patchJson(`/api/plans/${planId}/items/${input.dataset.itemNote}/`, { note: input.value }); }
            catch (error) { alert(error.message); }
        });
    });
    detail.querySelectorAll("[data-remove-item]").forEach(button => {
        button.addEventListener("click", async () => {
            try { await deleteJson(`/api/plans/${planId}/items/${button.dataset.removeItem}/`); await openDayPlan(planId); await loadPlans(); }
            catch (error) { alert(error.message); }
        });
    });
    detail.querySelectorAll("[data-move-item]").forEach(button => {
        button.addEventListener("click", async () => {
            const itemId = Number(button.dataset.moveItem);
            const direction = Number(button.dataset.direction);
            const index = items.findIndex(item => Number(item.id) === itemId);
            const swap = items[index + direction];
            if (!swap) return;
            try {
                await patchJson(`/api/plans/${planId}/items/${itemId}/`, { position: swap.position });
                await patchJson(`/api/plans/${planId}/items/${swap.id}/`, { position: items[index].position });
                await openDayPlan(planId);
            } catch (error) { alert(error.message); }
        });
    });
}


// ==========================================
// 18. ГЕНЕРАТОР ИДЕЙ НА ВЫХОДНЫЕ
// ==========================================

let inspirationPool = [];
let lastGeneratedIdeaId = null;

function updateIdeaContainers(markup) {
    ["generated-idea", "generated-idea-home"].forEach(id => {
        const target = document.getElementById(id);
        if (target) target.innerHTML = markup;
    });
}

async function loadInspirationPool() {
    const data = await fetchJson("/api/objects/?archived=false&status=want_to_visit&ordering=newest");
    inspirationPool = Array.isArray(data) ? data : (data.results || []);
    if (!inspirationPool.length) {
        updateIdeaContainers("<span>Сначала сохрани несколько интересных мест или событий — тогда будет из чего выбирать.</span>");
    }
}

function generateIdea() {
    const todayDate = new Date();
    const today = `${todayDate.getFullYear()}-${String(todayDate.getMonth() + 1).padStart(2, "0")}-${String(todayDate.getDate()).padStart(2, "0")}`;
    const candidates = inspirationPool.filter(item => !item.end_date || item.end_date >= today);
    if (!candidates.length) {
        updateIdeaContainers("<span>Пока нет подходящих идей. Добавь новое место или событие.</span>");
        return;
    }
    let choices = candidates.filter(item => Number(item.id) !== Number(lastGeneratedIdeaId));
    if (!choices.length) choices = candidates;
    const item = choices[Math.floor(Math.random() * choices.length)];
    lastGeneratedIdeaId = item.id;
    const photo = item.photos?.[0]?.image;
    const markup = `
        ${photo ? `<img src="${escapeHtml(photo)}" alt="${escapeHtml(item.title)}">` : `<div class="idea-placeholder">✦</div>`}
        <div class="generated-idea-copy">
            <span class="object-type">${escapeHtml(getTypeName(item.object_type))}</span>
            <h4>${escapeHtml(item.title)}</h4>
            <p>${escapeHtml(item.address || item.description || "Открой карточку, чтобы узнать подробности.")}</p>
            <button type="button" class="text-button open-generated-idea">Посмотреть подробнее →</button>
        </div>
    `;
    updateIdeaContainers(markup);
    document.querySelectorAll(".open-generated-idea").forEach(button => {
        button.addEventListener("click", () => showObjectModal(item));
    });
}

document.getElementById("generate-idea-button").addEventListener("click", generateIdea);
document.getElementById("generate-home-idea-button").addEventListener("click", generateIdea);


// ==========================================
// 19. УВЕДОМЛЕНИЯ И НАПОМИНАНИЯ
// ==========================================

async function loadNotifications(silent = false) {
    if (!currentUser) return;
    const data = await fetchJson("/api/notifications/");
    const count = Number(data.unread_count || 0);
    const badge = document.getElementById("notification-count");
    badge.textContent = count > 99 ? "99+" : String(count);
    badge.hidden = count === 0;
    if (silent) return;
    const list = document.getElementById("notifications-list");
    const notifications = data.results || [];
    if (!notifications.length) {
        list.innerHTML = '<div class="empty-state"><h3>Пока нет напоминаний</h3><p>Когда приблизится дата события или запланированного посещения, напомним об этом здесь.</p></div>';
        return;
    }
    list.innerHTML = notifications.map(item => `
        <article class="notification-card ${item.read_at ? "read" : "unread"}" data-notification-id="${item.id}">
            <div class="notification-dot"></div>
            <div class="notification-copy"><strong>${escapeHtml(item.title)}</strong><p>${escapeHtml(item.message)}</p><span>${formatDate(item.scheduled_at.slice(0, 10))}</span></div>
            <div class="notification-actions">
                ${item.object_id ? `<button type="button" class="text-button" data-open-notification-object="${item.object_id}">Открыть</button>` : ""}
                ${!item.read_at ? `<button type="button" class="text-button" data-read-notification="${item.id}">Прочитано</button>` : ""}
            </div>
        </article>
    `).join("");
    list.querySelectorAll("[data-read-notification]").forEach(button => {
        button.addEventListener("click", async () => {
            try { await postJson(`/api/notifications/${button.dataset.readNotification}/read/`, {}); await loadNotifications(); }
            catch (error) { alert(error.message); }
        });
    });
    list.querySelectorAll("[data-open-notification-object]").forEach(button => {
        button.addEventListener("click", async () => {
            const notificationId = button.closest("[data-notification-id]")?.dataset.notificationId;
            if (notificationId) await postJson(`/api/notifications/${notificationId}/read/`, {});
            await openObjectById(button.dataset.openNotificationObject);
            await loadNotifications(true);
        });
    });
}

document.getElementById("read-all-notifications").addEventListener("click", async () => {
    try { await postJson("/api/notifications/read-all/", {}); await loadNotifications(); }
    catch (error) { alert(error.message); }
});
