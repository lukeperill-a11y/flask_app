

Exercise 1: Role-based Student Management
  - Register picks a role (admin / viewer), stored in users.role
  - Admins: Add + Delete students.  Viewers: read-only list.
  - @admin_required blocks add/delete routes and flashes a permission warning.

Exercise 2: Profile Management with Image Upload
  - /profile : update display name, upload .jpg/.jpeg/.png
  - Validates extension + MIME type, secure_filename(), saved in static/uploads
  - Only current_user's row is edited.  2 MB limit.

Run:  pip install -r requirements.txt   then   python app.py
NOTE: delete instance/app.db if you copied an older database (new columns added).
