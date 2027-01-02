# Integración #74 — Appsmith: evaluación para UI interna y Cockpit P9

**Fecha:** 2027-01-02  
**Repositorio:** https://github.com/appsmithorg/appsmith  
**Licencia:** Apache License 2.0  
**Estado:** revisión de fuentes oficiales; instalación y runtime no verificados.

## 1. Capacidades confirmadas por upstream

Appsmith se describe como una plataforma low-code para crear aplicaciones internas: paneles administrativos, dashboards, herramientas operativas y aplicaciones CRUD.

- **Constructor visual:** widgets preconstruidos y composición de páginas.
- **Datasources:** conexiones a bases de datos y APIs REST/GraphQL.
- **Lógica de UI:** consultas y JavaScript para lógica de presentación y transformación.
- **SDLC:** sincronización con Git, ramas y flujos de colaboración/despliegue.
- **Self-hosting:** despliegue documentado con Docker y Kubernetes.
- **AI Agents:** el README del repositorio presenta una oferta de Appsmith Agents; no se asume que esté disponible en todas las ediciones ni que sustituya la orquestación CAYU.

## 2. Encaje con SCC-CAYU

La oportunidad más clara no es añadir otro motor, sino evaluar Appsmith como posible capa de presentación para el Cockpit P9.

| Responsabilidad | Sistema |
|---|---|
| Gobierno, identidad de proyecto, decisiones y autorizaciones | SCC |
| Ejecución de tareas, workers y operaciones | CAYU 0.37.0 |
| Cockpit y experiencia del operador | Cockpit SCC-CAYU actual; Appsmith solo como candidato de UI |
| Datos y APIs de lectura | APIs SCC autenticadas y con scopes mínimos |

## 3. Riesgo principal

Ya existe un Cockpit SCC-CAYU en el repositorio. Introducir Appsmith como segundo cockpit sin comparar y decidir la sustitución genera duplicación de UI, mantenimiento y rutas de autenticación. No se recomienda desplegarlo todavía.

Appsmith no debe:
- recibir workload tokens ni secretos de servicio;
- conceder permisos ni emitir autorizaciones;
- crear Snapshots o iniciar dispatch fuera de SCC;
- acceder directamente a SQLite ni a los almacenes canónicos.

## 4. Prueba mínima de adopción

1. Despliegue aislado de Appsmith Community Edition.
2. Prototipo de solo lectura conectado al endpoint de proyectos SCC.
3. Verificación de OIDC/SSO y de la sesión humana hasta el principal reconocido por SCC.
4. Prueba de autorización por proyecto y registro de auditoría.
5. Inspección del navegador para confirmar que no expone secretos ni tokens de workload.
6. Comparación de navegación, observabilidad y mantenimiento con el Cockpit actual.
7. Decisión documentada: conservar Cockpit actual, reemplazarlo o descartar Appsmith.

## 5. Evidencia y límites

- README y LICENSE del repositorio oficial revisados.
- Documentación oficial consultada.
- Instalación local: no realizada.
- Smoke test: no realizado.
- Integración SCC/CAYU: no realizada.
- Seguridad OIDC y aislamiento: no probados.

**Conclusión:** Appsmith se registra como candidato de frontend interno para P9, no como componente integrado. La prioridad sigue siendo cerrar el puente de identidad humana hacia SCC sin exponer credenciales al navegador.

## Fuentes

- https://github.com/appsmithorg/appsmith
- https://github.com/appsmithorg/appsmith/blob/master/LICENSE
- https://docs.appsmith.com/
