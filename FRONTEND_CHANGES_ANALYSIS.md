# Frontend (PyQt5) Changes Analysis

## Summary of Backend Changes That Need to Be Implemented in Frontend

Based on the backend improvements, here are the required changes for the PyQt5 frontend:

---

## 1. Code Format Validation ✅ REQUIRED

### Current State:
- Frontend allows any code format
- No validation for code length or starting values

### Required Changes:
- **Locations**: Validate 3-digit codes starting from 001 (reject 000)
- **Record Types**: Validate 3-digit codes starting from 001 (reject 000)
- **Record Owners**: Validate 4-digit codes starting from 0001 (reject 0000)
- **Other entities**: Current validation (if any)

### Implementation:
- Add validation in `save_item()` function
- Show error messages when invalid codes are entered
- Auto-pad codes with leading zeros (e.g., "1" → "001" or "0001")
- Reject all-zero codes ("000" and "0000")

**Files to Modify:**
- `frontend/main.py` - `save_item()` function (line ~994)
- `frontend/main.py` - `show_management_window()` function (line ~907)

---

## 2. Real-time Duplicate Validation ✅ REQUIRED

### Current State:
- No real-time duplicate checking
- Duplicates only detected on save

### Required Changes:
- Check for duplicate codes as user types (similar to backend)
- Check for duplicate names as user types
- Show warning messages immediately:
  - "Code already taken" for duplicate codes
  - "Entered [entity] already exists" for duplicate names
- Use debounced checks (500ms delay) to avoid excessive validation

### Implementation:
- Add QLineEdit textChanged signals
- Implement async/thread-based checking
- Show QLabel or status messages for warnings
- Style warnings with red/orange colors

**Files to Modify:**
- `frontend/main.py` - `show_management_window()` function
- Add validation helper functions

---

## 3. Automatic Uppercase Conversion ✅ REQUIRED

### Current State:
- Text inputs accept any case

### Required Changes:
- Convert all text input fields to uppercase automatically
- Convert as user types (real-time)
- Apply to: Name fields, Record Name field
- **NOT** to: Code fields (these are numeric)

### Implementation:
- Connect QLineEdit.textChanged signal
- Use `.textChanged.connect(lambda text: widget.setText(text.upper()))`
- Handle cursor position to prevent jumping

**Files to Modify:**
- `frontend/main.py` - `show_management_window()` function
- `frontend/main.py` - `setup_record_info_frame()` function (line ~370)
- `frontend/main.py` - Record Codes edit dialog (line ~1374)

---

## 4. Pagination for All Lists ✅ REQUIRED

### Current State:
- Lists show all items at once
- No pagination controls

### Required Changes:
- Add pagination to all DB management dialogs
- Default: 10 items per page
- User can adjust: 5, 10, 20, 50, 100 items per page
- Show pagination info: "Showing X-Y of Z items"
- Add Previous/Next buttons and page numbers

### Implementation:
- Use QTableWidget or QListWidget with pagination logic
- Add QComboBox for items per page selection
- Add QLabel for pagination info
- Add QPushButton for Previous/Next
- Implement page navigation logic

**Files to Modify:**
- `frontend/main.py` - `show_management_window()` function
- `frontend/main.py` - `show_record_codes_dialog()` function (line ~1250)
- Add pagination helper functions

---

## 5. DB Arrangements UI Update ✅ REQUIRED (Major Change)

### Current State:
- Uses modal dialogs (QDialog) for each entity type
- Sidebar with buttons that open separate dialogs

### Required Changes:
- Match backend UI style: In-canvas display
- Show entity list in main window area (not modal dialog)
- Add search bar at the top
- Add "Add New" button
- Display items in a table/list directly in the main content area
- Remove modal dialog approach

### Implementation:
- Create main DB Arrangements widget/layout
- Replace modal dialogs with widget switching
- Add search functionality
- Add inline add/edit forms or modals for add/edit actions
- Keep "View Record Codes" as a separate view/tab

**Files to Modify:**
- `frontend/main.py` - `init_ui()` function
- `frontend/main.py` - `show_management_window()` function (complete refactor)
- Add new DB Arrangements widget class

---

## 6. Remove Short Code Field ✅ CHECK NEEDED

### Current State:
- Need to verify if frontend uses short_code for Record Types

### Required Changes:
- If short_code field exists in Record Types, remove it
- Update any related validation or storage logic

**Files to Check:**
- `frontend/main.py` - `show_management_window()` for record_types
- `frontend/main.py` - Data structure (line ~60-67)

---

## 7. Scroll-to-Top Button ✅ REQUIRED

### Current State:
- No scroll-to-top functionality

### Required Changes:
- Add scroll-to-top button for long lists (100+ items)
- Button appears in bottom-right corner
- Shows only when scrolled down
- Smooth scroll animation

### Implementation:
- Add QPushButton with icon
- Position using layout or absolute positioning
- Monitor scroll position of QScrollArea or QListWidget
- Implement smooth scroll on click

**Files to Modify:**
- `frontend/main.py` - `show_management_window()` function
- `frontend/main.py` - `show_record_codes_dialog()` function
- Add scroll helper functions

---

## 8. Additional Improvements

### Validation Messages:
- Make error messages more user-friendly
- Use QMessageBox with proper styling
- Show validation feedback in real-time

### UI Consistency:
- Match backend color scheme if possible
- Use consistent button styles
- Add proper icons where applicable

### Performance:
- Optimize list rendering for large datasets
- Implement lazy loading if needed
- Cache search results

---

## Implementation Priority

1. **HIGH**: Code format validation (#1)
2. **HIGH**: Uppercase conversion (#3)
3. **MEDIUM**: Real-time duplicate checking (#2)
4. **MEDIUM**: Pagination (#4)
5. **MEDIUM**: DB Arrangements UI update (#5)
6. **LOW**: Scroll-to-top button (#7)
7. **LOW**: Remove short_code field (#6)

---

## Notes

- The frontend uses PyQt5, so all UI changes need to use PyQt5 widgets
- The data structure uses `db.json` file (different from backend's MySQL)
- Frontend may need to sync with backend if both are used
- Consider adding API integration option to connect frontend to backend

---

## Estimated Complexity

- **Code Validation**: Low-Medium
- **Duplicate Checking**: Medium
- **Uppercase Conversion**: Low
- **Pagination**: Medium
- **UI Refactor**: High (major change)
- **Scroll-to-Top**: Low

