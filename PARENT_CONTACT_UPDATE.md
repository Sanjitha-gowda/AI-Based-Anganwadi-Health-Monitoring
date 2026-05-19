# Parent Contact Update Feature

## Overview
Fixed the issue where parent phone and email couldn't be updated in the child-details page. Now workers can edit parent contact information through a dedicated modal.

## Changes Made

### Backend (workers.py)
**New Endpoint:** `PUT /workers/children/<child_id>/parent-contact`

**Features:**
- Allows workers to update parent's phone and email
- Validates worker role and anganwadi scoping
- Validates phone format (minimum 10 characters)
- Validates email format (contains @ and .)
- Returns clear error messages for validation failures
- Updates users table for the child's parent

**Request Body:**
```json
{
  "phone": "+918147529735",
  "email": "parent@example.com"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Parent contact information updated successfully"
}
```

### Frontend (child-details.html)

**Changes:**
1. Added "Edit Parent Contact" button in child info section (visible only to workers)
2. Created `editParentContactModal` with form for phone and email
3. Implemented `openEditParentContactModal()` function
4. Implemented `closeEditParentContactModal()` function  
5. Implemented `saveParentContact(event)` function with:
   - Client-side validation for email and phone
   - Error and success message display
   - Auto-reload of child details on success

**User Experience:**
- Worker clicks "Edit Parent Contact" button
- Modal opens with current parent email and phone pre-filled
- Worker updates either or both fields
- Click "Save" to submit
- Success/error messages displayed
- Modal closes and child details reload automatically

## Testing Instructions

1. **Login as Worker:**
   - Navigate to login page
   - Select "Worker" role
   - Enter anganwadi number
   - Login with test credentials

2. **View Child Details:**
   - Click on a child to view details
   - Scroll to child info section
   - Verify "Edit Parent Contact" button is visible (only for workers)

3. **Update Parent Contact:**
   - Click "Edit Parent Contact" button
   - Modal opens with current parent email/phone
   - Update email and/or phone
   - Click "Save"
   - Wait for success message
   - Verify details reload automatically
   - Refresh page and confirm changes persisted

4. **Validation Tests:**
   - Try saving with empty email and phone → should show error
   - Try saving with invalid email (no @) → should show error
   - Try saving with short phone (< 10 chars) → should show error
   - Try saving with valid phone and email → should succeed

## Database Requirements

Ensure your `users` table has:
- `phone` column (VARCHAR)
- `email` column (VARCHAR)

These columns should already exist if you've run the previous migrations.

## API Error Handling

The endpoint handles:
- Invalid user ID (401)
- Non-worker role (403)
- Child not found (404)
- Missing parent_id (400)
- Validation errors (400)
- Database errors (500)

All errors return descriptive messages for debugging.
