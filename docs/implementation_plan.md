# CelestScope Implementation Plan

## Load Testing
- [x] Create load test scenarios
- [x] Test with realistic user loads
- [x] Identify bottlenecks
- [x] Document performance benchmarks


## Security Testing
- [x] Perform penetration testing
- [x] Run OWASP ZAP scans
- [x] Test authentication bypass scenarios
- [x] Test authorization bypass scenarios
- [x] Test injection vulnerabilities
- [x] Document security findings and fixes

## Filter lists in backend
- [ ] Use acquisition time in recent scenes view
- [ ] Implement monitoring filtering in backend
- [ ] Implement scene filtering in backend
- [ ] Implement notification filtering in backend
- [ ] Implement user filtering in backend
- [ ] Convert frontend filtering to backend filtering


## End-to-End Testing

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

## Fix security findings

- [ ] Check findings from security testing
- [ ] Fix findings

## Change detection mode

## Super resolution

## Redis

- [ ] Use redis for altcha salt storage
- [ ] Use redis for other things

## Performance improvements

- [ ] DB pool to match worker thread pools
- [ ] Indexes for long queries in load test chockepoints
- [ ] Monitoring processing load testing
- [ ] Bulk write sql for endpoints like mark all as read instead of individual updates
- [ ] Convert API to async
