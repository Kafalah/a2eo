# ERPNext response-loss demo

v0.4.4 includes a real Frappe/ERPNext Purchase Order connector. Configure a Data custom field such as `custom_a2eo_effect_key`; mark it Unique if you intend to enable `effect_key_unique=True`.

Run `examples/aip_erpnext_response_loss_demo.py` with ERPNext token credentials and a Purchase Order JSON payload. The script performs a real create, deliberately drops the first successful confirmation, leaves the local Effect `RESERVED`, then reconciles by the stable effect key and confirms the existing Purchase Order without issuing a blind duplicate mutation.
