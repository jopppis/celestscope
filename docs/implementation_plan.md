# CelestScope Implementation Plan

## Afterwards

- [x] Allow marking notifications as read using push notifications
- [x] Add LLM rate limiting and cost tracking
- [x] Use high-quality satellite imagery examples in landing page
- [x] Test landing page load performance (target < 3 seconds)
- [x] Check tests in test_tiles.py
- [x] Add legal subpages (privacy policy, terms of service, etc.)
- [x] Rebrand backend and repository to CelestScope
- [x] Add CAPTCHA for registration/login

### Load Testing
- [x] Create load test scenarios
- [x] Test with realistic user loads
- [x] Identify bottlenecks
- [x] Document performance benchmarks


### Security Testing
- [ ] Perform penetration testing
- [ ] Run OWASP ZAP scans
- [ ] Test authentication bypass scenarios
- [ ] Test authorization bypass scenarios
- [ ] Test injection vulnerabilities
- [ ] Document security findings and fixes

### End-to-End Testing

- [x] Login flow (existing)
- [x] Signup flow (existing)
- [x] User settings (existing)
- [ ] Create monitoring flow (map wizard)
- [ ] View scenes on map
- [ ] Filter and search monitorings
- [ ] Admin workflows (user management, system stats)
- [ ] Scene detail view and download
- [ ] Interpretation viewing
- [ ] Notification management
- [ ] Data export flows
- [ ] Error handling scenarios
- [ ] Review refresh tokens with claude

### Change detection mode

### Super resolution

### Redis

- [ ] Use redis for altcha salt storage
- [ ] Use redis for other things

### Performance improvements

- [ ] DB pool to match worker thread pools
- [ ] Indexes for long queries in load test chockepoints
- [ ] Monitoring processing load testing
- [ ] Bulk write sql for endpoints like mark all as read instead of individual updates
- [ ] Convert API to async
