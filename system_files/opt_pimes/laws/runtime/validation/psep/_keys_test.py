
import sys,os
sys.path = [os.path.dirname(__file__)] + sys.path + ["/opt/pimes/laws/preprocessing_bundle/core","/opt/pimes/laws/preprocessing_bundle/data_fetching"]
from read_mdata import read_604rcsv_new_python
data = read_604rcsv_new_python(2026, 6, 11, "alr", "/opt/pimes/data/raw/")
print("TYPE:", type(data))
print("LEN:", len(data))
if isinstance(data, dict):
    for k,v in data.items():
        if hasattr(v, 'shape'):
            print("KEY %s: shape=%s dtype=%s" % (k, v.shape, v.dtype))
        else:
            print("KEY %s: type=%s len=%s" % (k, type(v).__name__, len(v) if hasattr(v,"__len__") else "N/A"))
