# Recluta Pronto Campaigns

Genera paquetes de campañas a partir de datos sanitizados de una vacante. El paquete contiene el PNG, los datos comerciales, el texto publicitario, las instrucciones de publicación y un manifiesto con hashes SHA-256.

El repositorio no acepta credenciales, historiales de WhatsApp, teléfonos de candidatos ni notas internas. Muse solo debe descargar y publicar `flyer.png` después de verificar `manifest.json`.

```powershell
python campaign.py vacancy.json --output-dir dist
```
