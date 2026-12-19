# Test Requirements

Target: `https://testautomationpractice.blogspot.com/`

## Functional requirements

- **REQ-01 — Data entry form:** Visitors can enter name, email, phone, and address, choose a gender and days, and select country/colors/list values.
- **REQ-02 — File upload:** The page accepts one file in the single-file control and multiple files in the multiple-file control.
- **REQ-03 — Static table:** The book table displays its expected headings and representative records.
- **REQ-04 — Dynamic table:** The dynamic process table displays process metrics and non-empty values.
- **REQ-05 — Pagination:** Selecting another page changes the products displayed in the paginated table.
- **REQ-06 — Dynamic button:** Activating the start control changes its state/label to the running state.
- **REQ-07 — Browser alerts:** Simple, confirmation, and prompt controls open the corresponding browser dialog and accept/dismiss input appropriately.
- **REQ-08 — Hover menu:** Hovering over the menu control reveals its submenu options.
- **REQ-09 — Double click:** The copy control transfers the source text to the destination field after a double-click.
- **REQ-10 — Drag and drop:** The draggable item can be dropped into the target area.
- **REQ-11 — Slider:** The price slider is rendered and its handle is keyboard-operable.
- **REQ-12 — Scrolling dropdown:** The page provides a selectable scrolling-dropdown control.
- **REQ-13 — Link labels:** Product and broken-link examples are rendered with their expected link destinations.

## Quality requirements

- Tests use Playwright's browser-backed locators and pytest fixtures, not fixed sleeps.
- Each test starts from a fresh page at the target URL.
- The target URL can be overridden with the `BASE_URL` environment variable.
- File-upload fixtures use temporary files and do not depend on checked-in binary files.
- Tests do not follow the intentionally broken external links.
