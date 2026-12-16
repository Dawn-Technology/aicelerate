---
description: plan.plan names a project skill; write-plan must hand the request to it.
timeout: 400
---

Write an implementation plan for this ticket:

HEALTH-1 Add a health endpoint
GET /health returns 200 with the body `ok`, so the load balancer can check the service. Other paths keep returning 404.
