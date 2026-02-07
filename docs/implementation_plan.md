# CelestScope Implementation Plan

## Afterwards

- [x] Allow marking notifications as read using push notifications
- [ ] Add LLM rate limiting and cost tracking
- [x] Use high-quality satellite imagery examples in landing page
- [x] Test landing page load performance (target < 3 seconds)
- [ ] Check tests in test_tiles.py
- [ ] Add CAPTCHA for registration/login
- [x] Add legal subpages (privacy policy, terms of service, etc.)
- [ ] Reduce duplication of geometry validation and other code between CreateMonitoringWizard and MonitoringAOIs and DrawingModeCard
- [x] Rebrand backend and repository to CelestScope

### Load Testing
- [ ] Create load test scenarios
- [ ] Test with realistic user loads
- [ ] Identify bottlenecks
- [ ] Test background job scaling
- [ ] Document performance benchmarks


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
