import os
import csv
from django.conf import settings
from eshopeapp.models import Product
from django.core.files import File

csv_file_path = os.path.join(settings.BASE_DIR, 'products.csv')
images_folder = os.path.join(settings.MEDIA_ROOT, 'product_images')

with open(csv_file_path, newline='', encoding='utf-8') as csvfile:
    reader = csv.DictReader(csvfile)
    for row in reader:
        image_path = os.path.join(images_folder, row['image'])
        if not os.path.exists(image_path):
            print(f"Image not found: {image_path} — Skipping.")
            continue
        with open(image_path, 'rb') as img_file:
            product = Product(
                name=row['name'],
                price=row['price'],
                description=row['description'],
                is_active=row['is_active'].lower() == 'true'
            )
            product.image.save(row['image'], File(img_file), save=True)
