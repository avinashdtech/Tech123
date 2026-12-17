
import asyncio
import json
from urllib.parse import urljoin, urlparse, urldefrag
from playwright.async_api import async_playwright

def classify_element(element):
    tag = (element.get("tag") or "").lower()
    text = (element.get("text") or "").lower()
    accessible_name = (element.get("accessible_name") or "").lower()
    placeholder = (element.get("placeholder") or "").lower()
    element_type = (element.get("type") or "").lower()
    role = (element.get("role") or "").lower()
    href = (element.get("href") or "").lower()

    hierarchy = element.get("hierarchy", [])

    parent_context = " ".join(
        str(item.get("text", ""))
        + " "
        + str(item.get("id", ""))
        + " "
        + str(item.get("class_name", ""))
        for item in hierarchy
    ).lower()

    combined = " ".join([
        text,
        accessible_name,
        placeholder,
        element_type,
        role,
        href,
        parent_context
    ])

    # Autocomplete input
    if (
        tag == "input"
        and (
            role == "combobox"
            or "auto-complete" in (element.get("class_name") or "").lower()
            or "autocomplete" in (element.get("html_id") or "").lower()
        )
    ):
        return "autocomplete_input"
      
    # Custom dropdown
    if (
        tag == "div"
        and element.get("is_interactive")
        and element.get("aria_has_popup") in ["listbox", "menu"]
    ):
        return "dropdown"

    # Date and time picker
    if tag == "input":
        html_id = (element.get("html_id") or "").lower()

        if "datetime" in html_id or "dateandtime" in html_id:
            return "datetime_picker"

    # Date picker
    if tag == "input":
        hierarchy = element.get("hierarchy", [])

        if any(
            "react-datepicker" in str(item.get("class_name", "")).lower()
            for item in hierarchy
        ):
            return "date_picker"

    # Radio button
    if tag == "input" and element_type == "radio":
        return "radio_button"
    
    # File upload
    if tag == "input" and element_type == "file":
        return "file_upload"

    # Checkbox
    if tag == "input" and element_type == "checkbox":
        return "checkbox"

    # Email input
    if tag == "input":
        if (
            element_type == "email"
            or "email" in accessible_name
            or "email" in placeholder
            or "email" in text
            or "email" in (element.get("html_id") or "").lower()
            or "@" in placeholder
        ):
            return "email_input"

    # Mobile number input
    if tag == "input":
        if (
            "mobile" in accessible_name
            or "phone" in accessible_name
            or "mobile" in placeholder
            or "phone" in placeholder
            or "mobile" in (element.get("html_id") or "").lower()
            or "phone" in (element.get("html_id") or "").lower()
        ):
            return "mobile_number_input"

    # Password input
    if "password" in combined or element_type == "password":
        if tag == "input":
            return "password_input"

    # Search
    if "search" in combined:
        if tag == "input":
            return "search_input"
        if tag == "button":
            return "search_action"

    # Login / authentication
    if any(word in combined for word in ["login", "log in", "sign in"]):
        return "login_action"

    # Registration
    if any(word in combined for word in ["sign up", "signup", "register", "create account"]):
        return "registration_action"

    # Purchase
    if any(word in combined for word in [
        "add to cart",
        "buy now",
        "purchase",
        "checkout",
        "shopping cart",
        "basket"
    ]):
        return "purchase_action"

    # Navigation
    if tag == "a" and href:
        return "navigation_link"

    # Buttons
    if tag == "button":
        return "generic_button"

    # Inputs
    if tag == "input":
        return "generic_input"

    # Text areas
    if tag == "textarea":
        return "text_input_area"

    # Dropdowns
    if tag == "select":
        return "dropdown"

    # Images
    if tag == "img":
        return "image"

    # Headings
    if tag in ["h1", "h2", "h3", "h4", "h5", "h6"]:
        return "heading"

    # Paragraphs
    if tag == "p":
        return "paragraph"

    # Generic interactive elements
    if element.get("is_interactive"):
        return "interactive_element"

    return "other"

def get_classification_confidence(element, category):
    text = (element.get("text") or "").lower()
    accessible_name = (element.get("accessible_name") or "").lower()
    placeholder = (element.get("placeholder") or "").lower()
    element_type = (element.get("type") or "").lower()

    combined = " ".join([
        text,
        accessible_name,
        placeholder,
        element_type
    ])

    strong_keywords = {
        "login_action": ["login", "log in", "sign in"],
        "registration_action": ["sign up", "signup", "register"],
        "purchase_action": ["add to cart", "buy now", "purchase", "checkout"],
        "search_action": ["search"],
        "email_input": ["email"],
        "password_input": ["password"]
    }

    keywords = strong_keywords.get(category, [])

    if any(keyword in combined for keyword in keywords):
        return 0.95

    if category in ["generic_button", "generic_input", "navigation_link"]:
        return 0.75

    if category == "other":
        return 0.40

    return 0.65

def detect_page_section(element):
    tag = (element.get("tag") or "").lower()

    hierarchy = element.get("hierarchy", [])

    # Inspect the element and its ancestors
    tags = [tag]
    identifiers = [
        element.get("html_id") or "",
        element.get("class_name") or ""
    ]

    for item in hierarchy:
        tags.append((item.get("tag") or "").lower())
        identifiers.append(item.get("id") or "")
        identifiers.append(item.get("class_name") or "")

    identifiers = " ".join(identifiers).lower()

    # Prioritize semantic HTML landmarks
    if "header" in tags:
        return "header"

    if "nav" in tags:
        return "navigation"

    if "main" in tags:
        return "main_content"

    if "footer" in tags:
        return "footer"

    if "aside" in tags:
        return "sidebar"
    
    # Main content containers
    if any(word in identifiers for word in [
        "home-body",
        "home-content",
        "category-cards",
        "main-content",
        "content-area"
    ]):
        return "main_content"
    
    if "form" in tags:
        return "form_section"

    # Check section names in IDs and classes
    if any(word in identifiers for word in ["hero", "banner"]):
        return "hero_section"

    if any(word in identifiers for word in ["sidebar", "side-bar"]):
        return "sidebar"

    if any(word in identifiers for word in ["footer"]):
        return "footer"

    if any(word in identifiers for word in ["header"]):
        return "header"

    if any(word in identifiers for word in ["navigation", "navbar"]):
        return "navigation"

    return "general_content"

async def discover_page_sections(page):
    sections = await page.locator(
        """
        header, nav, main, section, article, aside, footer,
        div.home-banner,
        div.home-content,
        div.home-body,
        div.category-cards
        """
    ).evaluate_all("""
        elements => elements.map((el, index) => {
            const rect = el.getBoundingClientRect();

            let section_type = "general_section";

            const tag = el.tagName.toLowerCase();
            const className = (
                typeof el.className === "string"
                    ? el.className
                    : ""
            ).toLowerCase();

            if (tag === "header") {
                section_type = "website_header";
            } else if (tag === "nav") {
                section_type = "navigation";
            } else if (tag === "footer") {
                section_type = "website_footer";
            } else if (tag === "main") {
                section_type = "main_content";
            } else if (tag === "section") {
                section_type = "content_section";
            } else if (tag === "article") {
                section_type = "article";
            } else if (tag === "aside") {
                section_type = "sidebar";
            } else if (className.includes("home-banner")) {
                section_type = "hero_section";
            } else if (className.includes("category-cards")) {
                section_type = "category_cards";
            } else if (
                className.includes("home-content") ||
                className.includes("home-body")
            ) {
                section_type = "main_content";
            }
            
            const parentSection = el.parentElement
                ? el.parentElement.closest(
                    "header, nav, main, section, article, aside, footer, " +
                    "div.home-banner, div.home-content, div.home-body, div.category-cards"
                )
                : null;

            return {
                id: index,
                tag: tag,
                section_type: section_type,

                parent_tag: parentSection
                    ? parentSection.tagName.toLowerCase()
                    : null,

                parent_class_name: parentSection &&
                    typeof parentSection.className === "string"
                        ? parentSection.className
                        : null,
                    
                html_id: el.id || null,
                class_name: typeof el.className === "string"
                    ? el.className.slice(0, 200)
                    : null,
                text: (el.innerText || "").trim().slice(0, 300),
                bounds: {
                    x: Math.round(rect.x),
                    y: Math.round(rect.y),
                    width: Math.round(rect.width),
                    height: Math.round(rect.height)
                }
            };
        })
    """)

    return sections

def build_section_tree(sections):
    section_map = {}

    # Create a node for every section
    for section in sections:
        node = section.copy()
        node["parent_id"] = None
        node["depth"] = 0
        node["children"] = []

        section_map[node["id"]] = node

    # Connect sections to their parents
    for section in sections:
        node = section_map[section["id"]]

        parent_class = section.get("parent_class_name")

        if parent_class:
            parent = next(
                (
                    item for item in section_map.values()
                    if item["class_name"] == parent_class
                    and item["id"] != node["id"]
                ),
                None
            )

            if parent:
                node["parent_id"] = parent["id"]
                parent["children"].append(node)

    # Calculate hierarchy depth
    def set_depth(node, depth):
        node["depth"] = depth

        for child in node["children"]:
            set_depth(child, depth + 1)

    # Find root sections
    roots = [
        node for node in section_map.values()
        if node["parent_id"] is None
    ]

    for root in roots:
        set_depth(root, 0)

    return roots

def connect_elements_to_sections(elements, sections):

    for element in elements:
        element["section_id"] = None
        element["section_type"] = None
        element["section_class_name"] = None

        ancestors = element.get("hierarchy", [])

        # Check ancestors from nearest to farthest
        for ancestor in ancestors:

            ancestor_tag = ancestor.get("tag")
            ancestor_class = ancestor.get("class_name")
            ancestor_id = ancestor.get("id")

            for section in sections:

                class_match = (
                    ancestor_class
                    and ancestor_class == section.get("class_name")
                )

                id_match = (
                    ancestor_id
                    and ancestor_id == section.get("html_id")
                )

                tag_match = (
                    ancestor_tag == section.get("tag")
                    and ancestor_tag in [
                        "header", "nav", "main",
                        "section", "article", "aside", "footer"
                    ]
                )

                if class_match or id_match or tag_match:
                    element["section_id"] = section["id"]
                    element["section_type"] = section["section_type"]
                    element["section_class_name"] = section.get("class_name")
                    element["page_section"] = section["section_type"]
                    break

            if element["section_id"] is not None:
                break

    return elements

def build_element_relationship_map(elements):
    relationship_map = []

    # Create a lookup of all scanned elements by ID
    element_lookup = {
        element["id"]: element
        for element in elements
    }

    # Build relationship information for each element
    for element in elements:
        element_id = element["id"]
        parent_id = element.get("parent_element_id")

        # Find all direct children of this element
        children = [
            child["id"]
            for child in elements
            if child.get("parent_element_id") == element_id
        ]

        # Get parent information
        parent = element_lookup.get(parent_id)

        relationship_map.append({
            "element_id": element_id,
            "tag": element.get("tag"),
            "accessible_name": element.get("accessible_name"),
            "text": element.get("text"),
            "parent_element_id": parent_id,
            "parent_tag": parent.get("tag") if parent else None,
            "children": children,
            "relationship_to_parent": element.get(
                "relationship_to_parent"
            )
        })

    return relationship_map


SCAN_SCRIPT = """
nodes => nodes.map((el, index) => {
    const rect = el.getBoundingClientRect();
    const style = window.getComputedStyle(el);

    const visible =
        rect.width > 0 &&
        rect.height > 0 &&
        style.display !== 'none' &&
        style.visibility !== 'hidden' &&
        style.opacity !== '0';

    if (!visible) return null;

    const tag = el.tagName.toLowerCase();
    const text = (el.innerText || el.value || '').trim();
    const aria = el.getAttribute('aria-label');
    const title = el.getAttribute('title');
    const placeholder = el.getAttribute('placeholder');
    const type = el.getAttribute('type');
    const name = el.getAttribute('name');
    const id = el.id;
    const testid = el.getAttribute('data-testid');
    const href = el.getAttribute('href');


    // --- FUNCTIONAL ATTRIBUTE CAPTURE ---
    const required = el.hasAttribute('required');
    const disabled = el.disabled === true;
    const readOnly = el.readOnly === true;

    const minLength = el.getAttribute('minlength');
    const maxLength = el.getAttribute('maxlength');
    const min = el.getAttribute('min');
    const max = el.getAttribute('max');
    const pattern = el.getAttribute('pattern');
    const value = el.value !== undefined ? el.value : null;

    // --- DATE PICKER RESTRICTION CAPTURE ---
    const datePickerInfo = {
        min_date: el.getAttribute('min') || null,
        max_date: el.getAttribute('max') || null,
        input_disabled: el.disabled === true,
        read_only: el.readOnly === true
    };

    const form = el.closest('form');

    const formInfo = form ? {
        id: form.id || null,
        name: form.getAttribute('name'),
        action: form.getAttribute('action'),
        method: (form.getAttribute('method') || 'get').toLowerCase()
    } : null;

    const labelText = el.labels
        ? Array.from(el.labels)
            .map(label => label.innerText.trim())
            .join(' ')
        : '';

    // Approximate semantic role
    let role = el.getAttribute('role');

    if (!role) {
        if (tag === 'button') role = 'button';
        else if (tag === 'a' && href) role = 'link';
        else if (tag === 'textarea') role = 'textbox';
        else if (tag === 'select') role = 'combobox';
        else if (tag === 'input') {
            if (type === 'checkbox') role = 'checkbox';
            else if (type === 'radio') role = 'radio';
            else if (type === 'submit' || type === 'button')
                role = 'button';
            else role = 'textbox';
        }
    }

    // Approximate accessible name
    let accessibleName = aria || title || '';

    if (!accessibleName && el.labels && el.labels.length) {
        accessibleName = Array.from(el.labels)
            .map(label => label.innerText.trim())
            .join(' ');
    }

    if (!accessibleName && tag === 'img') {
        accessibleName = el.getAttribute('alt') || '';
    }

    if (!accessibleName && text) {
        accessibleName = text.slice(0, 100);
    }

    if (!accessibleName && placeholder) {
        accessibleName = placeholder;
    }

    // Create locator candidates
    const locators = [];

    if (testid) {
        locators.push({
            strategy: 'test_id',
            value: testid,
            priority: 1
        });
    }

    if (role && accessibleName) {
        locators.push({
            strategy: 'role_and_name',
            role: role,
            name: accessibleName,
            priority: 2
        });
    }

    if (placeholder) {
        locators.push({
            strategy: 'placeholder',
            value: placeholder,
            priority: 3
        });
    }

    
    // Search button associated with a search input
    if (
        tag === 'button' &&
        el.parentElement &&
        el.parentElement.classList.contains('input-group')
    ) {
        const searchInput = el.parentElement.querySelector(
            'input[placeholder*="search" i], input[type="search"], input[id*="search" i]'
        );

        if (searchInput) {
            locators.push({
                strategy: 'search_button_sibling',
                value: '.input-group button',
                priority: 2
            });
        }
    }

    if (id) {
        locators.push({
            strategy: 'css_id',
            value: '#' + CSS.escape(id),
            priority: 4
        });
    }

    if (name) {
        locators.push({
            strategy: 'css_name',
            value: tag + '[name="' +
                name.replace(/"/g, '\\\\"') + '"]',
            priority: 5
        });
    }

    if (text && text.length < 100) {
        locators.push({
            strategy: 'text',
            value: text,
            priority: 6
        });
    }

    // --- ELEMENT HIERARCHY ---
    const hierarchy = [];
    let ancestor = el.parentElement;

    while (ancestor && hierarchy.length < 6) {
        const ancestorRect = ancestor.getBoundingClientRect();

        hierarchy.push({
            tag: ancestor.tagName.toLowerCase(),
            id: ancestor.id || null,
            class_name: typeof ancestor.className === 'string'
                ? ancestor.className.slice(0, 150)
                : null,
            role: ancestor.getAttribute('role'),
            text: (ancestor.innerText || '')
                .trim().slice(0, 150),
            bounds: {
                x: Math.round(ancestorRect.x),
                y: Math.round(ancestorRect.y),
                width: Math.round(ancestorRect.width),
                height: Math.round(ancestorRect.height)
            }
        });

        ancestor = ancestor.parentElement;
    }

    // --- ELEMENT RELATIONSHIP DETECTION ---
    let parentElement = el.parentElement;

    while (parentElement) {
        const parentRect = parentElement.getBoundingClientRect();
        const parentStyle = window.getComputedStyle(parentElement);

        const parentVisible =
            parentRect.width > 0 &&
            parentRect.height > 0 &&
            parentStyle.display !== 'none' &&
            parentStyle.visibility !== 'hidden' &&
            parentStyle.opacity !== '0';

        if (nodes.includes(parentElement) && parentVisible) {
            break;
        }

        parentElement = parentElement.parentElement;
    }

    const parentElementIndex = parentElement
        ? nodes.indexOf(parentElement)
        : null;
            
    const hasComboboxDescendant =
        el.querySelector('[role="combobox"]') !== null;

    return {
    id: index,

    is_interactive:
        ['button', 'a', 'input', 'textarea', 'select'].includes(tag) ||
        ['button', 'link', 'checkbox', 'radio', 'menuitem',
         'tab', 'switch', 'combobox', 'listbox', 'option'].includes(role) ||
        el.hasAttribute('onclick') ||
        el.hasAttribute('tabindex') ||
        el.hasAttribute('contenteditable') ||
        el.getAttribute('aria-haspopup') !== null ||
        el.getAttribute('aria-expanded') !== null,
        
    tag: tag,
        has_combobox_descendant: hasComboboxDescendant,
        class_name: el.className || null,
        debug_outer_html:
            (id === 'state' || id === 'city')
                ? el.outerHTML.slice(0, 1500)
                : null,
        debug_parent_outer_html:
            id === 'searchBox' && el.parentElement
                ? el.parentElement.outerHTML.slice(0, 2000)
                : null,
        aria_has_popup: el.getAttribute('aria-haspopup'),
        aria_expanded: el.getAttribute('aria-expanded'),
        tabindex: el.getAttribute('tabindex'),
        onclick: el.getAttribute('onclick'),
        category: el.dataset.category || null,
        text: text.slice(0, 300),
        accessible_name: accessibleName,
        role: role,
        type: type,
        placeholder: placeholder,
        value: value,
        html_id: id || null,
        name: name,
        href: href,
        required: required,
        disabled: disabled,
        read_only: readOnly,
        min_length: minLength,
        max_length: maxLength,
        min: min,
        max: max,
        pattern: pattern,
        date_picker_info: datePickerInfo,
        form_info: formInfo,
        label_text: labelText,
        locators: locators,
        bounds: {
            x: Math.round(rect.x),
            y: Math.round(rect.y),
            width: Math.round(rect.width),
            height: Math.round(rect.height)
        },
        hierarchy: hierarchy,
        parent_element_id: parentElementIndex,
        parent_tag: parentElement
            ? parentElement.tagName.toLowerCase()
            : null,
        relationship_to_parent: parentElement
            ? "child_of"
            : null,
    };
}).filter(Boolean)
"""

async def inspect_datepicker_calendar(page):
    # Open the date picker if it is currently closed
    date_inputs = page.locator(
        "input[id*='date'], input[class*='date']"
    )

    input_count = await date_inputs.count()
    print("DATE PICKER INPUTS FOUND:", input_count)

    if input_count > 0:
        try:
            await date_inputs.first.click(timeout=3000)
            print("DATE PICKER CLICKED SUCCESSFULLY")
            await page.wait_for_timeout(500)
        except Exception:
            pass
    calendar_count = await page.locator(
        ".react-datepicker"
    ).count()
    if calendar_count > 0:
        day_classes = await page.locator(
            ".react-datepicker__day"
        ).evaluate_all("""
            days => days.slice(0, 10).map(day => ({
                text: day.innerText.trim(),
                class_name: day.className,
                aria_disabled: day.getAttribute("aria-disabled"),
                aria_label: day.getAttribute("aria-label")
            }))
        """)

        print("CALENDAR DAY DETAILS:", day_classes)

    print("OPEN CALENDAR COUNT:", calendar_count)
        
    calendar_info = await page.locator(
        ".react-datepicker"
    ).evaluate_all("""
        calendars => calendars.map(calendar => {
            const monthYear = calendar.querySelector(
                ".react-datepicker__current-month"
            );

            const previousButton = calendar.querySelector(
                ".react-datepicker__navigation--previous"
            );

            const nextButton = calendar.querySelector(
                ".react-datepicker__navigation--next"
            );
            const previousDisabled = previousButton
                ? previousButton.disabled ||
                  previousButton.getAttribute("aria-disabled") === "true"
                : null;

            const nextDisabled = nextButton
                ? nextButton.disabled ||
                  nextButton.getAttribute("aria-disabled") === "true"
                : null;
            const previousNavigationInfo = previousButton
                ? {
                    aria_label: previousButton.getAttribute("aria-label"),
                    title: previousButton.getAttribute("title"),
                    disabled: previousDisabled
                }
                : null;

            const nextNavigationInfo = nextButton
                ? {
                    aria_label: nextButton.getAttribute("aria-label"),
                    title: nextButton.getAttribute("title"),
                    disabled: nextDisabled
                }
                : null;
            const allCalendarDates = Array.from(
                calendar.querySelectorAll(".react-datepicker__day")
            ).map(day => ({
                day_text: day.innerText.trim(),
                date_label: day.getAttribute("aria-label"),
                disabled:
                    day.classList.contains("react-datepicker__day--disabled") ||
                    day.getAttribute("aria-disabled") === "true",
                outside_current_month:
                    day.classList.contains("react-datepicker__day--outside-month")
            }));
            // Identify selectable dates in the displayed calendar
            const selectableDates = allCalendarDates
                .filter(day =>
                    !day.disabled &&
                    day.date_label &&
                    !day.outside_current_month
                )
                .map(day => {
                    const cleanDate = day.date_label
                        .replace(/^Choose \\w+, /, '')
                        .replace(/(\\d+)(st|nd|rd|th)/, '$1');

                    const parsedDate = new Date(cleanDate);

                    return {
                        date_label: day.date_label,
                        date: Number.isNaN(parsedDate.getTime())
                            ? null
                            : [
                                parsedDate.getFullYear(),
                                String(parsedDate.getMonth() + 1).padStart(2, '0'),
                                String(parsedDate.getDate()).padStart(2, '0')
                            ].join('-')
                    };
                })
                .filter(day => day.date !== null)
                .sort((a, b) => a.date.localeCompare(b.date));

            const earliestSelectableDate = selectableDates.length
                ? selectableDates[0].date
                : null;

            const latestSelectableDate = selectableDates.length
                ? selectableDates[selectableDates.length - 1].date
                : null;
            const disabledDates = Array.from(
                calendar.querySelectorAll(".react-datepicker__day")
            ).filter(day =>
                day.classList.contains("react-datepicker__day--disabled") ||
                day.getAttribute("aria-disabled") === "true"
            ).map(day => ({
                date: day.getAttribute("aria-label"),
                day_text: day.innerText.trim()
            }));

            return {
                displayed_month_year: monthYear
                    ? monthYear.innerText.trim()
                    : null,
                    
                all_calendar_dates: allCalendarDates,
                selectable_dates: selectableDates,
                earliest_selectable_date: earliestSelectableDate,
                latest_selectable_date: latestSelectableDate,
                has_previous_navigation: previousButton !== null,
                has_next_navigation: nextButton !== null,
                previous_navigation_info: previousNavigationInfo,
                next_navigation_info: nextNavigationInfo,

                disabled_dates: disabledDates,
                previous_navigation_disabled: previousDisabled,
                next_navigation_disabled: nextDisabled,
                disabled_date_count: disabledDates.length
            };
        })
    """)

    return calendar_info

async def scan_page_content(page):
    selector = (
        "button, a, input, textarea, select, img, "
        "[role], h1, h2, h3, h4, p, label, "
        "li, table, iframe, "
        "div, section, article, form, nav"
    )

    elements = await page.locator(selector).evaluate_all(
        SCAN_SCRIPT
    )

    datepicker_calendar_info = await inspect_datepicker_calendar(page)

    detected_sections = await discover_page_sections(page)

    section_tree = build_section_tree(detected_sections)

    connect_elements_to_sections(
        elements,
        detected_sections
    )

    element_relationship_map = build_element_relationship_map(
        elements
    )

    for element in elements:
        element["ai_category"] = classify_element(element)

        element.setdefault(
            "page_section",
            detect_page_section(element)
        )

        element["ai_confidence"] = get_classification_confidence(
            element,
            element["ai_category"]
        )

        confidence = element["ai_confidence"]

        if confidence >= 0.85:
            element["ai_confidence_level"] = "high"
        elif confidence >= 0.60:
            element["ai_confidence_level"] = "medium"
        else:
            element["ai_confidence_level"] = "low"

        element["ai_needs_review"] = confidence < 0.60

        validation_results = []

        for candidate in element.get("locators", []):
            strategy = candidate["strategy"]

            try:
                if strategy == "test_id":
                    locator = page.get_by_test_id(candidate["value"])

                elif strategy == "role_and_name":
                    locator = page.get_by_role(
                        candidate["role"],
                        name=candidate["name"],
                        exact=True
                    )

                elif strategy == "placeholder":
                    locator = page.get_by_placeholder(
                        candidate["value"],
                        exact=True
                    )

                elif strategy in ["css_id", "css_name"]:
                    locator = page.locator(candidate["value"])

                elif strategy == "search_button_sibling":
                    locator = page.locator(
                        'input[placeholder*="search" i], '
                        'input[type="search"], '
                        'input[id*="search" i]'
                    ).locator("xpath=..").locator("button")

                elif strategy == "text":
                    locator = page.get_by_text(
                        candidate["value"],
                        exact=True
                    )

                else:
                    continue

                count = await locator.count()

                validation_results.append({
                    "strategy": strategy,
                    "locator": candidate,
                    "match_count": count,
                    "status": (
                        "unique" if count == 1
                        else "ambiguous" if count > 1
                        else "not_found"
                    )
                })

            except Exception as error:
                validation_results.append({
                    "strategy": strategy,
                    "locator": candidate,
                    "status": "error",
                    "error": str(error)[:200]
                })

        element["locator_validation"] = validation_results

    section_summary = {}

    for element in elements:
        section = element.get(
            "page_section",
            "general_content"
        )

        section_summary[section] = (
            section_summary.get(section, 0) + 1
        )

    return {
        "website": page.url,
        "title": await page.title(),
        "detected_sections": detected_sections,
        "section_tree": section_tree,
        "section_summary": section_summary,
        "element_relationship_map": element_relationship_map,
        "datepicker_calendar_info": datepicker_calendar_info,
        "scan_summary": {
            "total_elements": len(elements),
            "interactive": sum(
                e["is_interactive"] for e in elements
            )
        },
        "elements": elements
    }

def normalize_url(url):
    parsed = urlparse(url)

    normalized_path = parsed.path.rstrip("/")

    if not normalized_path:
        normalized_path = "/"

    return parsed._replace(
        path=normalized_path,
        fragment=""
    ).geturl()

async def discover_internal_links(page, base_url):
    links = await page.locator("a[href]").evaluate_all("""
        elements => elements.map(el => el.href)
    """)

    base_domain = urlparse(base_url).netloc

    internal_links = set()

    for link in links:
        absolute_url = urljoin(base_url, link)
        absolute_url = normalize_url(absolute_url)

        parsed_url = urlparse(absolute_url)

        # Only allow HTTP and HTTPS links
        if parsed_url.scheme not in ("http", "https"):
            continue

        # Keep links belonging to the same domain
        if parsed_url.netloc != base_domain:
            continue

        internal_links.add(absolute_url)

    return sorted(internal_links)


async def scan_website(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page(viewport={
            "width": 1440,
            "height": 900
        })

        print("Opening:", url)

        await page.goto(url, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        # --- INTERNAL LINK DISCOVERY ---
        discovered_links = await discover_internal_links(
            page,
            page.url
        )

        print("\n--- DISCOVERED INTERNAL LINKS ---")

        for link in discovered_links:
            print(link)

        print("Total internal links:", len(discovered_links))

        selector = (
            "button, a, input, textarea, select, img, "
            "[role], h1, h2, h3, h4, p, label, "
            "li, table, iframe, "
            "div, section, article, form, nav"
        )

        elements = await page.locator(selector).evaluate_all(
            SCAN_SCRIPT
        )
        detected_sections = await discover_page_sections(page)
        section_tree = build_section_tree(detected_sections)
        connect_elements_to_sections(
            elements,
            detected_sections
        )
        element_relationship_map = build_element_relationship_map(
            elements
        )

        # --- LOCATOR VALIDATION ---
        for element in elements:
            element["ai_category"] = classify_element(element)

            # Detect date format
            if element["ai_category"] in ["date_picker", "datetime_picker"]:
                current_value = (element.get("value") or "").strip()

                if element["ai_category"] == "datetime_picker":
                    element["date_format"] = "MMMM DD, YYYY hh:mm A"
                elif "/" in current_value:
                    element["date_format"] = "MM/DD/YYYY"
                elif "-" in current_value:
                    element["date_format"] = "YYYY-MM-DD"
                else:
                    element["date_format"] = "unknown"
            
            # Detect autocomplete selection mode
            if element["ai_category"] == "autocomplete_input":
                html_id = (element.get("html_id") or "").lower()

                if "multiple" in html_id:
                    element["selection_mode"] = "multiple"
                else:
                    element["selection_mode"] = "single"
                    
            element.setdefault("page_section", detect_page_section(element))
            element["ai_confidence"] = get_classification_confidence(
                element,
                element["ai_category"]
            )
            confidence = element["ai_confidence"]

            if confidence >= 0.85:
                element["ai_confidence_level"] = "high"
            elif confidence >= 0.60:
                element["ai_confidence_level"] = "medium"
            else:
                element["ai_confidence_level"] = "low"

            element["ai_needs_review"] = confidence < 0.60

            validation_results = []

            for candidate in element.get("locators", []):
                strategy = candidate["strategy"]

                try:
                    if strategy == "test_id":
                        locator = page.get_by_test_id(candidate["value"])

                    elif strategy == "role_and_name":
                        locator = page.get_by_role(
                            candidate["role"],
                            name=candidate["name"],
                            exact=True
                        )

                    elif strategy == "placeholder":
                        locator = page.get_by_placeholder(
                            candidate["value"],
                            exact=True
                        )

                    elif strategy == "css_id":
                        locator = page.locator(candidate["value"])

                    elif strategy == "css_name":
                        locator = page.locator(candidate["value"])

                    elif strategy == "search_button_sibling":
                        locator = page.locator(
                            'input[placeholder*="search" i], '
                            'input[type="search"], '
                            'input[id*="search" i]'
                        ).locator("xpath=..").locator("button")

                    elif strategy == "text":
                        locator = page.get_by_text(
                            candidate["value"],
                            exact=True
                        )

                    else:
                        continue

                    count = await locator.count()

                    validation_results.append({
                        "strategy": strategy,
                        "locator": candidate,
                        "match_count": count,
                        "status": (
                            "unique" if count == 1
                            else "ambiguous" if count > 1
                            else "not_found"
                        )
                    })

                except Exception as error:
                    validation_results.append({
                        "strategy": strategy,
                        "locator": candidate,
                        "status": "error",
                        "error": str(error)[:200]
                    })

            element["locator_validation"] = validation_results
            
        # --- PAGE SECTION SUMMARY ---

        section_summary = {}

        for element in elements:
            section = element.get("page_section", "general_content")

            if section not in section_summary:
                section_summary[section] = 0

            section_summary[section] += 1
            
        result = {
            "website": page.url,
            "title": await page.title(),
            "detected_sections": detected_sections,
            "section_tree": section_tree,
            "section_summary": section_summary,
            "element_relationship_map": element_relationship_map,
            "scan_summary": {
                "total_elements": len(elements),
                "buttons": sum(
                    e["category"] == "button" for e in elements
                ),
                "links": sum(
                    e["category"] == "link" for e in elements
                ),
                "form_controls": sum(
                    e["category"] == "form_control"
                    for e in elements
                ),
                "images": sum(
                    e["category"] == "image" for e in elements
                ),
                "headings": sum(
                    e["category"] == "heading" for e in elements
                ),
                "interactive": sum(
                    e["is_interactive"] for e in elements
                )
            },
            "elements": elements
        }

        # --- MULTI-PAGE CRAWLING ---
        pages = [result.copy()]

        visited_urls = {
            normalize_url(page.url)
        }

        max_pages = 15

        print("\n--- SCANNING INTERNAL PAGES ---")

        # Use a queue to discover and scan pages recursively
        pending_links = list(discovered_links)

        while pending_links:

            if len(pages) >= max_pages:
                print("Maximum page limit reached.")
                break

            link = pending_links.pop(0)

            link = normalize_url(link)

            if link in visited_urls:
                continue

            visited_urls.add(link)

            try:
                print("\nScanning:", link)

                await page.goto(
                    link,
                    wait_until="domcontentloaded",
                    timeout=30000
                )

                await page.wait_for_timeout(2000)

                page_result = await scan_page_content(page)

                pages.append(page_result)

                print(
                    "Scanned successfully:",
                    page_result["title"],
                    "| Elements:",
                    page_result["scan_summary"]["total_elements"]
                )

                # Discover links from the newly scanned page
                new_links = await discover_internal_links(
                    page,
                    page.url
                )

                for new_link in new_links:
                    if new_link not in visited_urls:
                        pending_links.append(new_link)

            except Exception as error:
                print("Could not scan:", link)
                print("Reason:", str(error)[:200])
                
        # Preserve the original homepage result
        result["pages"] = pages

        result["crawl_summary"] = {
            "total_pages_scanned": len(pages),
            "max_pages": max_pages,
            "visited_urls": list(visited_urls)
        }

        # Return browser to homepage for screenshot
        await page.goto(
            url,
            wait_until="domcontentloaded"
        )

        await page.wait_for_timeout(2000)

        for page_data in result.get("pages", []):
            for element in page_data.get("elements", []):
                if element.get("ai_category") == "date_picker":
                    print(
                        "DATE FORMAT BEFORE SAVE:",
                        page_data.get("website"),
                        element.get("html_id"),
                        element.get("date_format")
                    )
            
        with open(
            "scan_result.json",
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                result,
                file,
                indent=2,
                ensure_ascii=False
            )


        # --- VISUAL ELEMENT OVERLAY ---
        await page.evaluate("""
        () => {
            // Remove any previous overlay
            const oldOverlay = document.getElementById('__agent_overlay__');
            if (oldOverlay) oldOverlay.remove();

            const overlay = document.createElement('div');
            overlay.id = '__agent_overlay__';

            Object.assign(overlay.style, {
                position: 'absolute',
                top: '0',
                left: '0',
                width: '0',
                height: '0',
                zIndex: '2147483647',
                pointerEvents: 'none'
            });

            document.body.appendChild(overlay);

            const selector = (
            'button, a, input, textarea, select, img, ' +
            '[role], h1, h2, h3, h4, p, label, li, table, iframe, ' +
            'div, section, article, form, nav'
            );

            const nodes = Array.from(document.querySelectorAll(selector));

            let detectedIndex = 0;

            nodes.forEach(el => {
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);

                const visible =
                    rect.width > 0 &&
                    rect.height > 0 &&
                    style.display !== 'none' &&
                    style.visibility !== 'hidden' &&
                    style.opacity !== '0';

                if (!visible) return;

                const x = rect.left + window.scrollX;
                const y = rect.top + window.scrollY;

                // Outline
                const box = document.createElement('div');
                Object.assign(box.style, {
                    position: 'absolute',
                    left: x + 'px',
                    top: y + 'px',
                    width: rect.width + 'px',
                    height: rect.height + 'px',
                    border: '2px solid #00AEEF',
                    boxSizing: 'border-box',
                    pointerEvents: 'none'
                });

                // Number label
                const label = document.createElement('div');
                label.textContent = detectedIndex;

                Object.assign(label.style, {
                    position: 'absolute',
                    left: x + 'px',
                    top: Math.max(0, y - 18) + 'px',
                    background: '#00AEEF',
                    color: '#FFFFFF',
                    fontSize: '12px',
                    fontWeight: 'bold',
                    padding: '2px 5px',
                    borderRadius: '3px',
                    fontFamily: 'Arial, sans-serif',
                    pointerEvents: 'none'
                });

                overlay.appendChild(box);
                overlay.appendChild(label);

                detectedIndex++;
            });
        }
        """)

        # Screenshot with visual overlay
        await page.screenshot(
            path="website_screenshot.png",
            full_page=True
        )


        print("\n--- SCAN SUMMARY ---")
        print(json.dumps(result["scan_summary"], indent=2))
        print("\nScan completed successfully!")
        print("JSON: scan_result.json")
        print("Screenshot: website_screenshot.png")

        await browser.close()

if __name__ == "__main__":
    url = input("Enter website URL: ").strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    asyncio.run(scan_website(url))
