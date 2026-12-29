# Código y tests

- README, `CLAUDE.md`, reglas, docstrings, comentarios, salida del programa y commits en castellano de España; identificadores en inglés.
- Los tests no llaman a la red; usan datos de ejemplo.
- Los archivos de tests nuevos añaden `src/` a `sys.path` antes de importar `deals_bot`, como los actuales.
- La demo debe seguir funcionando sin credenciales y solo con los datos de ejemplo: la CI la usa como prueba de humo.
