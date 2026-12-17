import json
import streamlit as st

st.set_page_config(
    page_title="Website Element Inspector",
    layout="wide"
)

st.title("🔍 Website Element Inspector")
st.caption("Browse, search and inspect elements detected by your scanner.")

# Load scan file
try:
    with open("scan_result.json", "r", encoding="utf-8") as f:
        data = json.load(f)
except FileNotFoundError:
    st.error("scan_result.json not found. Run scanner.py first.")
    st.stop()
except json.JSONDecodeError:
    st.error("The scan_result.json file is invalid.")
    st.stop()

elements = data.get("elements", [])

# Header information
st.subheader(data.get("title", "Untitled Website"))
st.write("Website:", data.get("website", "Unknown"))

summary = data.get("scan_summary", {})
section_summary = data.get("section_summary", {})

# Summary metrics
c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Elements", len(elements))
c2.metric(
    "Buttons",
    summary.get("buttons", 0)
)
c3.metric(
    "Links",
    summary.get("links", 0)
)
c4.metric(
    "Interactive",
    summary.get("interactive", 0)
)

st.divider()
st.header("Website Section Overview")

if section_summary:
    section_names = list(section_summary.keys())
    section_counts = list(section_summary.values())

    col1, col2 = st.columns([2, 1])

    with col1:
        st.bar_chart({
            "Elements": section_summary
        })

    with col2:
        st.write("**Section Details**")

        for section, count in section_summary.items():
            st.write(f"{section}: {count} elements")
else:
    st.info("No page section data available. Run the scanner again.")

# Website Section Hierarchy
st.divider()
st.header("Website Section Hierarchy")

section_tree = data.get("section_tree", [])


def display_section_tree(sections, elements, level=0):

    for section in sections:

        section_id = section.get("id")
        section_type = section.get("section_type", "Unknown")
        tag = section.get("tag", "Unknown")
        class_name = section.get("class_name", "")

        indent = "　" * level
        section_label = (
            f"{indent}{'└─ ' if level > 0 else ''}"
            f"{section_type} | {tag} | {class_name}"
        )

        # Find elements belonging to this section
        section_elements = [
            element for element in elements
            if element.get("section_id") == section_id
        ]

        with st.expander(
            f"{section_label} ({len(section_elements)} elements)"
        ):

            st.write("**Section Information**")


            st.json({
                "Section ID": section_id,
                "Section Type": section_type,
                "Tag": tag,
                "Class Name": class_name,
                "Depth": section.get("depth", 0),
                "Parent ID": section.get("parent_id"),
                "Position and Dimensions": section.get("bounds", {})
            })

        
            # Display section dimensions visually
            bounds = section.get("bounds", {})

            st.write("**Section Position & Dimensions**")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "X Position",
                f"{bounds.get('x', 0)} px"
            )

            col2.metric(
                "Y Position",
                f"{bounds.get('y', 0)} px"
            )

            col3.metric(
                "Width",
                f"{bounds.get('width', 0)} px"
            )

            col4.metric(
                "Height",
                f"{bounds.get('height', 0)} px"
            )


            st.write(
                f"**Elements in this section: {len(section_elements)}**"
            )


            for element in section_elements:

                element_label = (
                    element.get("accessible_name")
                    or element.get("text")
                    or element.get("tag")
                    or "Unnamed element"
                )

                st.markdown(
                    f"**{element.get('tag', 'Unknown')}** | "
                    f"{element_label}"
                )

                st.caption(
                    f"AI Category: {element.get('ai_category', 'Not classified')} "
                    f"| Confidence: {element.get('ai_confidence', 'N/A')} "
                    f"| Interactive: {element.get('is_interactive', False)}"
                )


        # Display child sections at the same expander level
        children = section.get("children", [])

        if children:
            display_section_tree(
                children,
                elements,
                level + 1
            )

if section_tree:
    display_section_tree(section_tree, elements)
else:
    st.info("No section hierarchy available. Run scanner.py again.")

# DOM Element Relationship Analysis
st.divider()
st.header("DOM Element Relationships")

relationship_map = data.get("element_relationship_map", [])

if relationship_map:

    element_lookup = {
        element.get("id"): element
        for element in elements
    }

    relationship_rows = []

    for relationship in relationship_map:

        element_id = relationship.get("element_id")
        parent_id = relationship.get("parent_element_id")

        element = element_lookup.get(element_id, {})
        parent = element_lookup.get(parent_id, {})

        element_name = (
            element.get("accessible_name")
            or element.get("text")
            or element.get("tag")
            or "Unnamed element"
        )

        parent_name = (
            parent.get("accessible_name")
            or parent.get("text")
            or parent.get("tag")
            or "No parent"
        )

        relationship_rows.append({
            "Element ID": element_id,
            "Element": str(element_name)[:80],
            "Tag": relationship.get("tag"),
            "Parent ID": parent_id,
            "Parent": str(parent_name)[:80],
            "Child IDs": str(relationship.get("children", [])),
            "Child Count": len(relationship.get("children", []))
        })

    st.write(
        f"Total relationships analyzed: {len(relationship_rows)}"
    )

    st.dataframe(
        relationship_rows,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info(
        "No element relationship data available. "
        "Run scanner.py again."
    )

# Search and filters
col1, col2 = st.columns([2, 1])

with col1:
    search = st.text_input(
        "Search elements",
        placeholder="Search text, ID, class, tag, role..."
    )

with col2:
    categories = sorted(set(
        e.get("category", "other") or "other"
        for e in elements
    ))

    selected_categories = st.multiselect(
        "Filter categories",
        categories,
        default=categories
    )

# Interactive DOM Tree
st.divider()
st.subheader("Interactive DOM Tree")

if relationship_map:

    # Build a lookup using element IDs
    element_lookup = {
        element.get("id"): element
        for element in elements
    }

    # Group child relationships by parent ID
    children_map = {}

    for relationship in relationship_map:
        parent_id = relationship.get("parent_element_id")

        if parent_id is not None:
            children_map.setdefault(parent_id, []).append(
                relationship.get("element_id")
            )

    # Find elements that have no parent
    root_elements = [
        relationship
        for relationship in relationship_map
        if relationship.get("parent_element_id") is None
    ]

    def display_dom_children(element_id, level=1):

        child_ids = children_map.get(element_id, [])

        for child_id in child_ids:

            child = element_lookup.get(child_id, {})

            child_name = (
                child.get("accessible_name")
                or child.get("text")
                or child.get("tag")
                or "Unnamed element"
            )

            child_name = str(child_name).replace("\n", " ")[:70]

            indent = "　" * level


            st.write(
                f"{indent}└─ **{child.get('tag', 'Unknown')}** "
                f"| {child_name} | ID: {child_id}"
            )

            st.caption(
                f"AI Category: {child.get('ai_category', 'Not classified')} "
                f"| Interactive: {child.get('is_interactive', False)} "
                f"| Section: {child.get('section_type') or child.get('page_section') or 'Unknown'}"
            )

            # Display the next level of children
            display_dom_children(child_id, level + 1)

    # Display each root as a separate expandable section
    for root in root_elements:

        root_id = root.get("element_id")
        root_element = element_lookup.get(root_id, {})

        root_name = (
            root_element.get("accessible_name")
            or root_element.get("text")
            or root_element.get("tag")
            or "Unnamed element"
        )

        root_name = str(root_name).replace("\n", " ")[:70]

        child_count = len(children_map.get(root_id, []))

        with st.expander(
            f"{root_element.get('tag', 'Unknown')} | "
            f"{root_name} | ID: {root_id} "
            f"({child_count} direct children)"
        ):


            st.write("**Root Element Information**")

            st.caption(
                f"AI Category: {root_element.get('ai_category', 'Not classified')} "
                f"| Interactive: {root_element.get('is_interactive', False)} "
                f"| Section: {root_element.get('section_type') or root_element.get('page_section') or 'Unknown'}"
            )

            st.write("**DOM Descendants**")

            display_dom_children(root_id)

else:
    st.info("No DOM relationship data available.")

# Filter elements
filtered = []

for e in elements:
    category = e.get("category") or "other"

    if category not in selected_categories:
        continue

    searchable = " ".join([
        str(e.get("text", "")),
        str(e.get("tag", "")),
        str(e.get("role", "")),
        str(e.get("html_id", "")),
        str(e.get("class_name", "")),
        str(e.get("name", "")),
        str(e.get("accessible_name", "")),
        str(e.get("ai_category", "")),
    ]).lower()

    if search.lower() in searchable:
        filtered.append(e)

st.write(f"### Results: {len(filtered)} elements")

# Element list
for i, element in enumerate(filtered):
    label = (
        element.get("accessible_name")
        or element.get("text")
        or element.get("html_id")
        or element.get("tag")
        or "Unnamed element"
    )

    label = str(label).replace("\n", " ")[:80]

    with st.expander(
        f"{element.get('tag', '?')} | {label}"
    ):
        left, right = st.columns(2)

        with left:
            st.write("**Basic Information**")
            st.json({
                "category": element.get("category"),
                "AI Category": element.get("ai_category"),
                "AI Confidence": element.get("ai_confidence"),
                "tag": element.get("tag"),
                "role": element.get("role"),
                "text": element.get("text"),
                "accessible_name": element.get("accessible_name"),
                "html_id": element.get("html_id"),
                "class_name": element.get("class_name"),
                "type": element.get("type"),
                "name": element.get("name"),
                "href": element.get("href"),
                "placeholder": element.get("placeholder"),
                
            })

        with right:
            st.write("**Position & Size**")
            st.json(element.get("bounds", {}))

            st.write("**Locator Validation**")
            st.json(
                element.get("locator_validation", [])
            )

        st.write("**Locator Candidates**")
        st.json(element.get("locators", []))

        st.write("**DOM Hierarchy**")
        st.json(element.get("hierarchy", []))

# Download filtered elements
filtered_json = json.dumps(
    filtered,
    indent=2,
    ensure_ascii=False
)

st.download_button(
    label="Download filtered elements",
    data=filtered_json,
    file_name="filtered_elements.json",
    mime="application/json"
)

# Screenshot
st.divider()

st.header("AI Classification Review")

review_elements = [
    e for e in elements
    if e.get("ai_needs_review", False)
]

high_count = sum(
    1 for e in elements
    if e.get("ai_confidence_level") == "high"
)

medium_count = sum(
    1 for e in elements
    if e.get("ai_confidence_level") == "medium"
)

low_count = sum(
    1 for e in elements
    if e.get("ai_confidence_level") == "low"
)

c1, c2, c3 = st.columns(3)

c1.metric("High Confidence", high_count)
c2.metric("Medium Confidence", medium_count)
c3.metric("Low Confidence", low_count)

st.subheader("Elements Needing Review")

st.write(
    f"Found {len(review_elements)} elements that need manual review."
)

if review_elements:
    for element in review_elements:
        label = (
            element.get("accessible_name")
            or element.get("text")
            or element.get("tag")
            or "Unnamed element"
        )

        with st.expander(str(label)[:80]):
            st.write("Category:", element.get("ai_category"))
            st.write("Confidence:", element.get("ai_confidence"))
            st.write("Confidence Level:", element.get("ai_confidence_level"))
            st.write("Tag:", element.get("tag"))
            st.write("Text:", element.get("text"))
else:
    st.success("No low-confidence elements found!")
    
st.subheader("Website Screenshot")

try:
    st.image(
        "website_screenshot.png",
        caption="Last scanned website",
        use_container_width=True
    )
except Exception:
    st.warning("Screenshot not found.")
