# UC-001 — Emergency Spare-Part Procurement + Logistics

Synthetic scenario:

- Plant: `plant-a`
- Equipment: `PUMP-07`
- Part: `6205-2RS`
- Quantity: `2 EA`
- Internal available inventory: `0`
- Failure horizon: `12h`
- Required arrival: `<= 8h`
- Supplier A: 320 CNY/EA, stock 10, prep 1h
- Supplier B: 280 CNY/EA, stock 20, prep 8h
- Transport A: 5h, 400 CNY
- Transport B: 14h, 200 CNY

The planner must not optimize only unit price. It must choose a feasible procurement + transport combination under policy constraints.
