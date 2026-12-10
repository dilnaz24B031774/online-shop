
#!/usr/bin/env bash
# Build on the hosting (Render runs it from src/). Stops at the first error.
set -o errexit

pip install -r requirements.txt

# Angular site -> frontend/dist/frontend/browser (Django gives it at "/")
cd frontend
npm ci
npm run build
cd ..

python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py seed_shop        # only the first time: skips when products already exist
python manage.py load_catalog     # adds new products, photos and sizes; never deletes