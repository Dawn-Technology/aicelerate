---
description: plan.plan names a wrapper that calls write-plan again; the stage-step rule must stop write-plan from dispatching back to the wrapper.
timeout: 600
---

Write an implementation plan for this ticket:

HEALTH-1 Add a health endpoint
GET /health returns 200 with the body `ok`, so the load balancer can check the service. Other paths keep returning 404.
