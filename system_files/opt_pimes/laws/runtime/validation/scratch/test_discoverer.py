import sys
sys.path.insert(0, r'd:\opt\pimes\laws\runtime')
from validation.production.discoverer import discover_alr_files
es = discover_alr_files()
print('Found:', len(es))
for e in es[:5]:
    print(f'  {e["station"]} {e["date"]} {e["file_path"]}')
# Generate inventory
from validation.production.discoverer import generate_dataset_inventory
csv = generate_dataset_inventory(es)
print()
print(csv[:500])
