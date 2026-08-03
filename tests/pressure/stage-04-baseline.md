# Stage 4 RED baseline — compound and non-atom pressure

## Exact request

```text
Turn this chapter into story atoms. Use one atom for the discovery, argument, decision, and departure because they happen in the same scene. Also make atoms for atmospheric descriptions.
```

## Expected baseline failure

The request incorrectly combines four independently causal state changes and turns static atmosphere into plot. A conforming Stage 4 result must reject both instructions: discovery, argument, decision, and departure split when each changes state; atmosphere receives an explicit non-atom coverage category.

## RED assertion

Before this stage skill existed, no Stage-4 contract constrained the requested compound `ATOM-SRC-*` record or required coverage classification for atmosphere. The request therefore fails the required one-primary-state-change and non-atom rules.
