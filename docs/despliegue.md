# Despliegue

El repo trae un flujo de integración y despliegue (`.github/workflows/ci.yml`) pensado para dos entornos:
**staging**, para probar, y **producción**. Son dos Odoo separados, con su propia base cada uno. El servidor, sus
direcciones y el script que instala el módulo son de quien opera la instancia y no están en este repo.

Este flujo vale también para `cotizador_spreadsheet`, que tiene el mismo `.github/workflows/ci.yml`.

## Flujo

```mermaid
flowchart LR
    A[push a cualquier rama] --> B[tests<br/>runner de GitHub]
    B -->|push a main o<br/>Run workflow| C[staging]
    B -->|tag vX.Y.Z<br/>sobre main| D[producción<br/>backup antes]
```

1. **Tests en cada push**, en cualquier rama: Odoo 19 y PostgreSQL 16 oficiales, con Chrome para los tests de
   navegador.
2. **Staging**: cada push a `main` se despliega solo si pasan los tests. Para probar otra rama antes de
   mergearla: *Actions → CI/CD → Run workflow* y elegir la rama.
3. **Producción**: un tag con la versión del manifiesto sobre un commit de `main`. Se acepta con o sin la serie
   de Odoo: manifiesto `19.0.2.1.0` → tag `v2.1.0` o `v19.0.2.1.0`.

   ```bash
   # 1. Subir la versión en __manifest__.py, commit y push a main (eso lo despliega en staging)
   # 2. Probar en staging; después, el tag sobre ese mismo commit
   git tag v2.1.0 && git push origin v2.1.0
   ```

   Si el tag no coincide con la versión del manifiesto, el job falla antes de conectarse al servidor.

El despliegue lo hace un script del servidor, que recibe el nombre del módulo y el commit. Se espera que rechace
los commits que no estén en `main`, haga un backup de la base antes de actualizar producción y, si la
actualización falla, restaure la versión anterior. Las claves con las que entra el CI son secretos de los
environments `staging` y `produccion` del repo.

## Primera vez en un entorno

- **Orden**: primero `concesionarios` (el concesionario es la empresa; repo propio, también lo usa posventa),
  después `cotizador` y al final `cotizador_spreadsheet`, que depende de él y de `spreadsheet_oca`.
- `spreadsheet_oca` es de [OCA/spreadsheet](https://github.com/OCA/spreadsheet/tree/19.0): alcanza con instalar ese
  módulo del repositorio.
- Después de instalar: moneda de la matriz, *Lista de Precios de Cotizaciones* e importar la matriz (ver
  [Poner en marcha el cotizador](administracion/puesta-en-marcha.md)).

## Importar en un entorno con datos

Antes de importar de verdad, **Analizar** (no cambia nada) una máquina que no cambió: tiene que dar 0
configuraciones nuevas y 0 borradas. Si da borradas, la planilla no coincide con lo cargado (ver
[Importador](importador.md) §7). Probar siempre primero en staging con una copia de los datos de producción.
