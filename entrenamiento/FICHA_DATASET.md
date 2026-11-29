# Ficha del dataset · PolypGen (CP-01, RF-001.1, RF-001.2)

| Campo | Valor |
| --- | --- |
| Nombre | PolypGen 2021 Multi-Center Data, versión 2 (`PolypGen2021_MultiCenterData_v2.zip`) |
| Procedencia | Synapse (Sage Bionetworks), proyecto `syn26376615`, archivo `syn29367913` |
| Verificación del archivo | MD5 `212668c77b5f0e2bd44b7e0c6a7f8fae` (coincide con el publicado en Synapse); 2,39 GB |
| Licencia | CC BY 4.0. Se permite el uso académico con atribución. El portal prohíbe redistribuir copias: el dataset **no** se sube a este repositorio. |
| Cita obligatoria | Ali, S., Jha, D., Ghatwary, N., et al. (2023). A multi-centre polyp detection and segmentation dataset for generalisability assessment. *Scientific Data, 10*, 75. https://doi.org/10.1038/s41597-023-01981-y |
| Modalidad | Imágenes de colonoscopia de luz blanca (fotogramas únicos y secuencias de video) |
| Población | Pacientes de seis centros (C1 a C6) en Europa y África del Norte. El dataset está desidentificado y no publica edad, sexo ni otros datos demográficos por imagen. |
| Contenido | 8.037 fotogramas: 3.762 con pólipo y 4.275 sin pólipo (según Synapse) |
| Etiquetas | Máscara binaria del pólipo por imagen positiva (y cajas derivadas). En este proyecto la máscara se convierte en cajas YOLO (una por región conectada) y se usa completa para medir Dice e IoU. |
| Versión usada | v2 (12/04/2022) |

## Criterios de inclusión y exclusión

Los aplica la celda 2.3 del cuaderno (`ColorrectalAI_YOLO_ajustado.ipynb`) y quedan registrados en `descartes_polypgen.csv` y `particion_polypgen.json`.

- **Incluida como positiva:** imagen con máscara en la misma carpeta equivalente (3.761 imágenes).
- **Incluida como negativa:** imagen de una carpeta de negativas (`negativeOnly`, 2.523 imágenes).
- **Excluida (6.378 imágenes):** imagen sin máscara y fuera de una carpeta de negativas, porque no se sabe si tiene pólipo. En su mayoría son copias de `imagesAll_positive` (duplicados de los centros), imágenes con cajas dibujadas (`bbox_image`) y fotogramas de secuencias sin máscara. Cada una está en `descartes_polypgen.csv` con su motivo (DEF-07).
- **Máscaras sin regiones de tamaño suficiente (641):** la máscara existe pero solo tiene manchas menores al 0,05 % de la imagen. Esas imágenes quedan como «sin pólipo».

## Partición por centro (CP-03, RF-002.2)

Ningún centro aparece en dos grupos y, por lo tanto, ningún paciente tampoco.

| Grupo | Centros | Imágenes | Con pólipo |
| --- | --- | --- | --- |
| Entrenamiento | C1, C2, C3, C4 y secuencias sin centro en el nombre | 4.825 | 2.507 |
| Validación | C5 | 939 | 206 |
| Prueba | C6 (imágenes únicas y secuencias `seq*_C6`) | 520 | 407 |

## Posibles sesgos y limitaciones

- **Desbalance de prevalencia entre grupos:** 22 % de imágenes con pólipo en validación (C5) frente a 78 % en prueba (C6). Esto afecta la calibración de la confianza (ver `calibracion_seg-0.1.json`).
- **Secuencias sin centro en el nombre (3.585 imágenes):** se envían a entrenamiento. Las secuencias de C6 sí tienen el centro en el nombre y van a prueba, así que la prueba no se contamina; las de C5 podrían estar entre ellas.
- **Diversidad de equipos y operadores:** cada centro usa endoscopios y protocolos distintos. Es útil para medir generalización, pero hace que el desempeño varíe según el centro.
- **Pólipos muy pequeños:** las regiones menores al 0,05 % del área se ignoran al crear las cajas.
- **Uso:** solo académico y experimental. No constituye diagnóstico médico.
