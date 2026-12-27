# Modelos de IA (artefactos separados del código)

Esta carpeta contiene `labels.txt` y, en ejecución local o en el servidor, el
modelo Keras de Dra. Los pesos (`.h5`, `.hdf5`, `.keras`) **no se versionan en
Git**: están excluidos en `.gitignore` y se gestionan como artefactos de
release. Ver `docs/MODEL_MANAGEMENT.md` para el procedimiento completo y los
perfiles responsables.

## Artefacto actual

| Campo | Valor |
| --- | --- |
| Archivo | `keras_model_20260122_3c-100xc-Aug.h5` |
| Tamaño | 2 453 440 bytes (~2,34 MiB) |
| SHA-256 | `df1ae753d7a89471f444fb9962857b8ad65fd361ffef09cda81051ef5e7d2bbf` |
| Ruta en la app | `models/keras_model_20260122_3c-100xc-Aug.h5` (`DRA_MODEL_PATH`) |
| Uso | Clasificación de imágenes de lunares en Dra y PielSegura |
| Estado de publicación | Pendiente de verificar derechos de distribución antes de subirlo a un release público |

`labels.txt` se versiona como referencia de clases, pero el predictor actual de
Dra usa dos etiquetas de salida (`Benigno` / `¡REVISAR!`); revise la
correspondencia si cambia de modelo.

## Descarga recomendada (GitHub Releases)

El modelo se adjunta a un release etiquetado, no a la rama `main`. Desde el
servidor (sustituya `<TAG>` por la etiqueta publicada, por ejemplo
`model-v1`):

```bash
cd /home/USUARIO/liiial_web
curl -fL -o models/keras_model_20260122_3c-100xc-Aug.h5 \
  "https://github.com/dtp7/liiial-web/releases/download/<TAG>/keras_model_20260122_3c-100xc-Aug.h5"
echo "df1ae753d7a89471f444fb9962857b8ad65fd361ffef09cda81051ef5e7d2bbf  models/keras_model_20260122_3c-100xc-Aug.h5" | sha256sum -c -
```

En Windows/PowerShell:

```powershell
Invoke-WebRequest -Uri "https://github.com/dtp7/liiial-web/releases/download/<TAG>/keras_model_20260122_3c-100xc-Aug.h5" `
  -OutFile "models\keras_model_20260122_3c-100xc-Aug.h5"
(Get-FileHash "models\keras_model_20260122_3c-100xc-Aug.h5" -Algorithm SHA256).Hash.ToLower()
# Debe coincidir con df1ae753d7a89471f444fb9962857b8ad65fd361ffef09cda81051ef5e7d2bbf
```

## Reglas

- No suba el `.h5` con `git add -f` ni lo incluya en el ZIP del código.
- Si los pesos cambian, publique un release nuevo, actualice el SHA-256 en este
  archivo y en `docs/MODEL_MANAGEMENT.md`, y mantenga el release anterior para
  poder volver atrás.
- Verifique los derechos de autor y la licencia del modelo y de los datos de
  entrenamiento antes de hacerlo público. La licencia GPL-3.0-or-later del
  código no decide por sí sola la licencia de los pesos.
- No exponga `models/` bajo `/static/` ni por ningún endpoint público; el
  servidor solo necesita permisos de lectura para la cuenta de la app.
