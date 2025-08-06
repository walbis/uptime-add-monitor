# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Status
This appears to be an empty repository. Once the Uptime Kuma codebase is cloned or added, this file should be updated with the actual project structure and commands.

## Expected Development Commands (Update when code is present)
Based on typical Node.js projects like Uptime Kuma:
- `npm install` - Install dependencies
- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run test` - Run tests
- `npm run lint` - Run linting
- `npm run start` - Start production server

## Expected Architecture (Update when code is present)
Uptime Kuma typically follows this structure:
- **Frontend**: Vue.js application for the monitoring dashboard
- **Backend**: Node.js/Express server with Socket.IO for real-time updates
- **Database**: SQLite for storing monitor configurations and status data
- **Monitoring Engine**: Core logic for checking service availability
- **Notification System**: Integration with various notification providers

## Key Areas to Explore (Once code is present)
- `/server/` - Backend API and monitoring logic
- `/src/` - Frontend Vue.js application
- `/db/` - Database schema and migrations
- `/extra/` - Additional tools and configurations
- Monitor types and their implementations
- Notification provider integrations
- Real-time communication via Socket.IO

## Notes
- This repository currently contains no source code
- Update this file once the Uptime Kuma codebase is added
- Check package.json for actual scripts and dependencies
- Review README.md for project-specific setup instructions