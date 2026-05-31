# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

### Changed

### Deprecated

### Removed

### Fixed

### Security

## [0.15.0] - 2026-06-01
### Added

- Rate-limit to emails

### Changed

- Use Sonnet 4.6

## [0.14.4] - 2026-04-16
### Changed

- Update dependencies

## [0.14.3] - 2026-04-16
### Changed

- Trigger release

## [0.14.2] - 2026-04-16
### Changed

- Bump dependencies

## [0.14.1] - 2026-03-27
### Changed

- Bump dependencies

## [0.14.0] - 2026-03-06
### Added

- Settings tabs to url

### Fixed

- Avoid dual deployments causing resources running out

## [0.13.2] - 2026-03-06
### Fixed

- Verify email token verification loop causing massive amount of errors

## [0.13.1] - 2026-02-25
### Fixed

- Normalize Sentinel-2 mosaic tile paths in HTTP metrics labels to prevent high cardinality (`/sentinel2-mosaic/{z}/{x}/{y}.png`)

## [0.13.0] - 2026-02-21
### Added

- Github Actinons workflow for releases

## [0.12.8] - 2026-02-21
### Changed

- Move filtering and sorting of tables to backend
- Use sensible limits for requests

### Removed

- index.html offline mode

### Fixed

- Try to avoid white screen after deployment

## [0.12.7] - 2026-02-18
### Fixed

- Monitoring stats calculation

## [0.12.6] - 2026-02-18
### Changed

- Use eager loading for notifications
- Use eager loading for monitorings
- Use eager loading for interpretations
- Avoid n+1 queries for monitorings summary

## [0.12.5] - 2026-02-18
### Changed

- Use eager loading for scenes

### Fixed

- Handle css preloading errors after new deployment

## [0.12.4] - 2026-02-16
### Changed

- Try to force page reload on new service worker deployment

## [0.12.3] - 2026-02-16
### Changed

- Avoid initializing S3 client on every request
- Move S3 operations to storage service

## [0.12.2] - 2026-02-15
### Changed

- Do full reload on error boundary try again button click

### Fixed

- Catch deployment caused chunk load failures in error boundary where they are handled

## [0.12.1] - 2026-02-15
### Fixed

- Access to renamed attributes

## [0.12.0] - 2026-02-15
### Added

- Add notification pills to monitoring page

## [0.11.0] - 2026-02-15
### Added

- Backup mechanism
- Add minimum data coverage to monitoring

### Changed

- Process monitorings every 15 min
- Mark notifications as read when viewing scene details

## [0.10.5] - 2026-02-11
### Changed

- Use version queries in icons

## [0.10.4] - 2026-02-11
### Changed

- Try to autoreload on new deployment
- Update icon bg color
- Prefer favicon over apple touch icons

## [0.10.3] - 2026-02-11
### Changed

- Improve icon generation

### Fixed

- Backend crashing issue

## [0.10.2] - 2026-02-10
### Changed

- Dummy release to test pwa reloading

## [0.10.1] - 2026-02-10
### Added

- Update PWA prompt

### Changed

- Remove dev dependencies from production image
- Improve release script with semantic versioning

### Fixed

- Try to avoid PWA misbehaving after new release

## [0.10.0] - 2026-02-10

Not released.

## [0.9.9] - 2026-02-10
### Changed

- Optimize docker build times

## [0.9.8] - 2026-02-10
### Changed

- Autoupdate PWA

## [0.9.7] - 2026-02-10
### Changed

- Renovate configs

## [0.9.6] - 2026-02-10
### Changed

- Avoid upstream changes causing issues in release

## [0.9.5] - 2026-02-10
### Changed

- Dummy release to test pwa update

## [0.9.4] - 2026-02-09
### Fixed

- Security tests failing

## [0.9.3] - 2026-02-09
### Added

- Simple security tests

## [0.9.2] - 2026-02-09
### Changed

- Dummy release to test pwa update

## [0.9.1] - 2026-02-09
### Changed

- Dummy release to test pwa update

## [0.9.0] - 2026-02-08
### Added

- CAPTCHA
- Show login error message in login page
- Load testing framework

### Changed

- Improve login redirect error handling logic
- Show logout reason in login page after logout

### Fixed

- Do not redirect to login on failed login

## [0.8.1] - 2026-02-07
### Added

- LLM rate limits

### Changed

- Increase use case image sizes on mobile

## [0.8.0] - 2026-02-06
### Added

- Mark as read to notification actions

## [0.7.0] - 2026-02-06
### Added

- Privacy policy and terms of service pages

### Changed

- Optimize page loading speed
- Remove calls to google
- Improve accessibility

### Fixed

- Fix console errors

## [0.6.6] - 2026-02-04
### Fixed

- g in Hero text being only partially visible

## [0.6.5] - 2026-02-04
### Changed

- Trigger release

## [0.6.4] - 2026-02-04
### Changed

- Backend rebranding

## [0.6.3] - 2026-02-03
### Changed

- Add more icons to improve ios firefox pwa support

## [0.6.2] - 2026-02-03
### Added

- View all button for monitorings in overview

## [0.6.1] - 2026-02-02
### Changed

- More rebranding

## [0.6.0] - 2026-02-02
### Changed

- Rebrand frontend to CelestScope

## [0.5.4] - 2026-02-01
### Changed

- Improved visuals of use cases

## [0.5.3] - 2026-01-31
### Added

- Handle some stale sessions little better

### Changed

- Improve use case texts
- Use euros like proper people

## [0.5.2] - 2026-01-31
### Fixed

- Try to fix scheduler not seeing new monitorings after triggering

## [0.5.1] - 2026-01-31
### Added

- Use case images

## [0.5.0] - 2026-01-30
### Added

- Monitoring end time for admins

## [0.4.2] - 2026-01-30
### Changed

- Relax monitoring name and definition constraints

### Fixed

- Search bar cursor positioning

## [0.4.1] - 2026-01-30
### Fixed

- Migration

## [0.4.0] - 2026-01-30
### Added

- Refresh tokens for longer lived sessions

### Fixed

- Overlapping map elements
- Style switcher tap on outside
- Map element sizes on mobile
- Avoid search zoom on tap on ios

## [0.3.1] - 2026-01-29
### Added

- LLM consumption metrics

## [0.3.0] - 2026-01-29
### Added

- Map search

### Changed

- New map style control

## [0.2.1] - 2026-01-28
### Added

- S3 metrics to dashboard

### Fixed

- Prometheus multiprocessing setup

## [0.2.0] - 2026-01-26
### Added

- Sentinel-2 base map layer
- Filter by AOI dropdown in scenes list
- Smaller thumbnails for scenes

### Changed

- Autofix self intersecting polygons in drawing mode
- Use layer images from frontend

### Fixed

- Fix stale database connections causing scheduler to fail finding existing monitorings

## [0.1.14] - 2026-01-23
### Changed

- Normalize tile path logging

## [0.1.13] - 2026-01-22
### Changed

- Improve map control visuals

### Fixed

- Avoid double logging

## [0.1.12] - 2026-01-22
### Changed

- Use wide events in logging of scheduler
- Improve scene reprocessing

### Fixed

- Fix issues in drawing mode

## [0.1.11] - 2026-01-21
### Changed

- Do not let user change email in verify email sent page

### Fixed

- Fix issues in drawing mode

## [0.1.10] - 2026-01-21
### Changed

- Heading visuals

### Fixed

- Handle deployment chunk changes

## [0.1.9] - 2026-01-20
### Added

- Workflow dispatch for production deployment

### Changed

- Improve drawing mode
- Reduce top margin on small devices.
- Emit json logs

## [0.1.8] - 2026-01-20
### Changed

- Reduce technical jargon
- Include map tools in full screen
- Show polygon related map hints only on polygon mode

## [0.1.7] - 2026-01-19
### Changed

- Improved visuals of push notification subscription

## [0.1.6] - 2026-01-19
### Fixed

- Avoid mixing staging and production images

## [0.1.5] - 2026-01-19
### Added

- Add subscription status to monitoring push config

### Fixed

- Fix verification email page immidiate redirect

## [0.1.4] - 2026-01-19
### Fixed

- Routing with multiple envs

## [0.1.3] - 2026-01-19

### Fixed

- Deployment flow

## [0.1.2] - 2026-01-19

### Added

- Release automation with changelog management

## [0.1.1] - 2026-01-19

### Fixed

- Trigger deploy

## [0.1.0] - 2026-01-19

### Added

- Initial release of Skyglass satellite imagery monitoring platform
- User authentication with email verification
- Area of Interest (AOI) management via web UI
- Monitoring definitions (pre-defined and user-defined)
- Sentinel-2 satellite imagery integration via Planetary Computer
- LLM-based scene interpretation with structured JSON output
- Event detection and user notifications
- Push notification support via VAPID
- Email notifications
- PostgreSQL + PostGIS database with Alembic migrations
- React + TypeScript frontend with MapLibre GL
- Docker Compose deployment
- GitHub Actions CI/CD pipeline

[Unreleased]: https://github.com/jopppis/celestscope/compare/v0.15.0...HEAD
[0.15.0]: https://github.com/jopppis/celestscope/compare/v0.14.4...v0.15.0
[0.14.4]: https://github.com/jopppis/celestscope/compare/v0.14.3...v0.14.4
[0.14.3]: https://github.com/jopppis/celestscope/compare/v0.14.2...v0.14.3
[0.14.2]: https://github.com/jopppis/celestscope/compare/v0.14.1...v0.14.2
[0.14.1]: https://github.com/jopppis/celestscope/compare/v0.14.0...v0.14.1
[0.14.0]: https://github.com/jopppis/celestscope/compare/v0.13.2...v0.14.0
[0.13.2]: https://github.com/jopppis/celestscope/compare/v0.13.1...v0.13.2
[0.13.1]: https://github.com/jopppis/celestscope/compare/v0.13.0...v0.13.1
[0.13.0]: https://github.com/jopppis/celestscope/compare/v0.12.8...v0.13.0
[0.12.8]: https://github.com/jopppis/celestscope/compare/v0.12.7...v0.12.8
[0.12.7]: https://github.com/jopppis/celestscope/compare/v0.12.6...v0.12.7
[0.12.6]: https://github.com/jopppis/celestscope/compare/v0.12.5...v0.12.6
[0.12.5]: https://github.com/jopppis/celestscope/compare/v0.12.4...v0.12.5
[0.12.4]: https://github.com/jopppis/celestscope/compare/v0.12.3...v0.12.4
[0.12.3]: https://github.com/jopppis/celestscope/compare/v0.12.2...v0.12.3
[0.12.2]: https://github.com/jopppis/celestscope/compare/v0.12.1...v0.12.2
[0.12.1]: https://github.com/jopppis/celestscope/compare/v0.12.0...v0.12.1
[0.12.0]: https://github.com/jopppis/celestscope/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/jopppis/celestscope/compare/v0.10.5...v0.11.0
[0.10.5]: https://github.com/jopppis/celestscope/compare/v0.10.4...v0.10.5
[0.10.4]: https://github.com/jopppis/celestscope/compare/v0.10.3...v0.10.4
[0.10.3]: https://github.com/jopppis/celestscope/compare/v0.10.2...v0.10.3
[0.10.2]: https://github.com/jopppis/celestscope/compare/v0.10.1...v0.10.2
[0.10.1]: https://github.com/jopppis/celestscope/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/jopppis/celestscope/compare/v0.9.9...v0.10.0
[0.9.9]: https://github.com/jopppis/celestscope/compare/v0.9.8...v0.9.9
[0.9.8]: https://github.com/jopppis/celestscope/compare/v0.9.7...v0.9.8
[0.9.7]: https://github.com/jopppis/celestscope/compare/v0.9.6...v0.9.7
[0.9.6]: https://github.com/jopppis/celestscope/compare/v0.9.5...v0.9.6
[0.9.5]: https://github.com/jopppis/celestscope/compare/v0.9.4...v0.9.5
[0.9.4]: https://github.com/jopppis/celestscope/compare/v0.9.3...v0.9.4
[0.9.3]: https://github.com/jopppis/celestscope/compare/v0.9.2...v0.9.3
[0.9.2]: https://github.com/jopppis/celestscope/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/jopppis/celestscope/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/jopppis/celestscope/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/jopppis/celestscope/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/jopppis/celestscope/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/jopppis/celestscope/compare/v0.6.6...v0.7.0
[0.6.6]: https://github.com/jopppis/celestscope/compare/v0.6.5...v0.6.6
[0.6.5]: https://github.com/jopppis/celestscope/compare/v0.6.4...v0.6.5
[0.6.4]: https://github.com/jopppis/celestscope/compare/v0.6.3...v0.6.4
[0.6.3]: https://github.com/jopppis/celestscope/compare/v0.6.2...v0.6.3
[0.6.2]: https://github.com/jopppis/celestscope/compare/v0.6.1...v0.6.2
[0.6.1]: https://github.com/jopppis/celestscope/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/jopppis/celestscope/compare/v0.5.4...v0.6.0
[0.5.4]: https://github.com/jopppis/celestscope/compare/v0.5.3...v0.5.4
[0.5.3]: https://github.com/jopppis/celestscope/compare/v0.5.2...v0.5.3
[0.5.2]: https://github.com/jopppis/celestscope/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/jopppis/celestscope/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/jopppis/celestscope/compare/v0.4.2...v0.5.0
[0.4.2]: https://github.com/jopppis/celestscope/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/jopppis/celestscope/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/jopppis/celestscope/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/jopppis/celestscope/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/jopppis/celestscope/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/jopppis/celestscope/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/jopppis/celestscope/compare/v0.1.14...v0.2.0
[0.1.14]: https://github.com/jopppis/celestscope/compare/v0.1.13...v0.1.14
[0.1.13]: https://github.com/jopppis/celestscope/compare/v0.1.12...v0.1.13
[0.1.12]: https://github.com/jopppis/celestscope/compare/v0.1.11...v0.1.12
[0.1.11]: https://github.com/jopppis/celestscope/compare/v0.1.10...v0.1.11
[0.1.10]: https://github.com/jopppis/celestscope/compare/v0.1.9...v0.1.10
[0.1.9]: https://github.com/jopppis/celestscope/compare/v0.1.8...v0.1.9
[0.1.8]: https://github.com/jopppis/celestscope/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/jopppis/celestscope/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/jopppis/celestscope/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/jopppis/celestscope/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/jopppis/celestscope/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/jopppis/celestscope/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/jopppis/celestscope/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/jopppis/celestscope/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/jopppis/celestscope/releases/tag/v0.1.0
