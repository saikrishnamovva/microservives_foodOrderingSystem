# Food Ordering System — Microservices Architecture

## Services

### Users Service
Owns:
- user accounts
- authentication
- JWT issuing

Does NOT own:
- orders
- payments
- notifications

---

### Menu Service
Owns:
- restaurants
- menu items
- pricing
- availability

Does NOT own:
- orders
- inventory decisions

---

### Orders Service
Owns:
- order lifecycle
- order status state machine
- order history

Does NOT own:
- payment logic
- menu prices long-term

---

### Payments Service
Owns:
- payment attempts
- payment status
- async success/failure simulation

Does NOT own:
- order lifecycle decisions

---

### Notifications Service
Owns:
- sending notifications
- logging delivery

Does NOT own:
- business decisions

---

### API Gateway
Owns:
- routing
- auth enforcement
- request correlation

Does NOT own:
- business logic
