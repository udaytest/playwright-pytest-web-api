# Test Cases

| ID | Requirement | Test scenario | Expected result |
|---|---|---|---|
| TC-01 | REQ-01 | Enter valid profile data, select gender/day and choose list values | All fields retain the selected values |
| TC-02 | REQ-02 | Upload a temporary file using the single-file control | The control reports the selected file |
| TC-03 | REQ-02 | Upload two temporary files using the multiple-file control | Both files appear in the control's selected file list |
| TC-04 | REQ-03 | Inspect the static book table | Headers and representative book rows are present |
| TC-05 | REQ-04 | Inspect dynamic process metrics | CPU, memory, network, and disk metrics are displayed |
| TC-06 | REQ-05 | Select another pagination page | Product rows change to the selected page's content |
| TC-07 | REQ-06 | Activate the dynamic button | Button transitions from START to its running state |
| TC-08 | REQ-07 | Open and accept the simple alert | A browser alert appears and is accepted |
| TC-09 | REQ-07 | Accept and dismiss the confirmation dialog | Dialog is shown; the selected action is processed |
| TC-10 | REQ-07 | Submit text through the prompt dialog | Prompt opens with a message and accepts entered text |
| TC-11 | REQ-08 | Hover over the menu button | Its submenu becomes visible |
| TC-12 | REQ-09 | Double-click Copy Text | Destination field contains the source text |
| TC-13 | REQ-10 | Drag the draggable item to the drop target | Drop target contains the dropped item |
| TC-14 | REQ-11 | Focus and operate the price slider | Slider handle exposes a value and responds to keyboard input |
| TC-15 | REQ-12 | Inspect the scrolling dropdown options | A dropdown with multiple selectable options is available |
| TC-16 | REQ-13 | Inspect product and broken-link examples | Expected product labels and example error-code links are present |

## Execution notes

These are black-box UI checks against a live third-party practice site. The suite asserts observable UI behavior and avoids assumptions about backend persistence. Live content and third-party site changes can affect results.
