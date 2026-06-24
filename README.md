# Grudder Analytics Backend Sync

A FastAPI-based backend service for synchronizing analytics data from multiple advertising platforms (Meta/Facebook and Google Ads) into a centralized MongoDB database. The service provides real-time data synchronization, WebSocket support, and automated scheduling capabilities.

## 🚀 Features

- **Multi-Platform Support**: Integrates with Meta/Facebook Ads and Google Ads APIs
- **Real-time Synchronization**: Automated data sync with configurable scheduling
- **WebSocket Support**: Real-time updates and notifications
- **Comprehensive Analytics**: Campaigns, ad sets, ads, creatives, and performance insights
- **Asset Management**: Image, video, and carousel asset processing
- **RESTful API**: Well-structured API endpoints for all operations
- **Docker Support**: Containerized deployment with AWS Secrets Manager integration
- **Async Processing**: High-performance async/await architecture

## 🏗️ Architecture

### Core Components

- **API Layer**: FastAPI-based REST API with WebSocket support
- **Service Layer**: Business logic for data processing and platform integration
- **Pipeline Layer**: Data processing workflows for Meta and Google platforms
- **Database Layer**: MongoDB with Beanie ODM for data persistence
- **Scheduler**: APScheduler for automated sync operations
- **WebSocket**: Real-time communication for sync status updates

### Data Flow

1. **Integration Setup**: Configure platform connections with access tokens
2. **Entity Processing**: Fetch metadata for campaigns, ad sets, and ads
3. **Insights Collection**: Gather performance metrics and analytics data
4. **Asset Processing**: Download and process creative assets (images, videos, carousels)
5. **Data Storage**: Store processed data in MongoDB collections
6. **Sync Logging**: Track sync status and maintain audit trails

## 📁 Project Structure

```
grudder-analytics-app-backend-sync/
├── app/
│   ├── api/
│   │   ├── controllers/          # API endpoint handlers
│   │   │   ├── common_controllers/  # Shared functionality
│   │   │   ├── google/             # Google Ads specific endpoints
│   │   │   └── meta/               # Meta/Facebook specific endpoints
│   │   ├── routes.py              # API route configuration
│   │   └── schema/                 # Pydantic schemas for validation
│   ├── config/
│   │   ├── env.py                 # Environment configuration
│   │   └── logger.py              # Logging configuration
│   ├── cron/
│   │   └── cron.py                # Scheduler and job management
│   ├── database/
│   │   ├── connection.py          # MongoDB connection setup
│   │   ├── models/                # Database models
│   │   │   ├── common/            # Shared models
│   │   │   ├── google/            # Google-specific models
│   │   │   └── meta/              # Meta-specific models
│   │   └── repositories/          # Data access layer
│   ├── pipeline/
│   │   ├── google.py              # Google Ads data processing
│   │   └── meta.py                # Meta/Facebook data processing
│   ├── services/
│   │   ├── common/                # Shared business logic
│   │   ├── google/                # Google-specific services
│   │   ├── meta/                  # Meta-specific services
│   │   └── web_socket/            # WebSocket management
│   └── utils/                     # Utility functions
├── main.py                        # Application entry point
├── requirements.txt               # Python dependencies
├── Dockerfile                     # Container configuration
├── entrypoint.sh                  # Container startup script
└── README.md                      # This file
```

## 🛠️ Technology Stack

- **Framework**: FastAPI 0.115.0
- **Database**: MongoDB with Motor (async driver)
- **ODM**: Beanie (async MongoDB ODM)
- **Scheduler**: APScheduler
- **Authentication**: JWT tokens
- **Logging**: Logtail integration
- **Containerization**: Docker
- **Cloud**: AWS Secrets Manager integration

## 📋 Prerequisites

- Python 3.12+
- MongoDB instance
- AWS CLI (for production deployment)
- Meta/Facebook Ads API access
- Google Ads API access

## 🚀 Installation & Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd grudder-analytics-app-backend-sync
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file with the following variables:

```env
# Application Configuration
APPLICATION_NAME=Grudder Analytics API
API_VERSION=v1
PORT=8000

# Database Configuration
MONGO_URI=mongodb://localhost:27017
DATABASE=grudder_analytics
INSIGHTFIELDS_COLLECTION=insight_fields
METADATAFIELDS_COLLECTION=metadata_fields
ENTITIES_COLLECTION=entities
ENTITY_DATA_COLLECTION=entity_data
INTEGRATION_COLLECTION=integrations
INSIGHTS_DATA_COLLECTION=insights_data
CREATIVE_COLLECTION=creatives
ASSET_COLLECTION=assets
SYNC_LOG_COLLECTION=sync_logs
JOB_COLLECTION=jobs
PLATFORM_COLLECTION=platforms

# Logging Configuration
LOGGER_SOURCE_TOKEN=your_logtail_token

# Meta Configuration
META_BASE_URL=https://graph.facebook.com
META_VERSION=v18.0

# Google Configuration
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=your_redirect_uri
DEVELOPER_TOKEN=your_developer_token
GOOGLE_VERSION=v14

# Scheduler Configuration
SCHEDULE_HOUR=2
SCHEDULE_MINUTE=0
```

### 4. Run the Application

#### Local Development

```bash
# Using the entrypoint script
./entrypoint.sh run_local

# Or directly with uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### Production with Docker

```bash
# Build the image
docker build -t grudder-analytics-sync .

# Run with AWS Secrets Manager
docker run -e PROJECT=your-project-name grudder-analytics-sync run your-secret-id
```

## 📡 API Endpoints

### Common Endpoints

- `GET /api/v1/` - API version and application info
- `GET /api/v1/integration/` - Integration management
- `POST /api/v1/sync/` - Manual sync triggers

### Meta/Facebook Endpoints

- `GET /api/v1/meta/identities/` - Account identities
- `GET /api/v1/meta/entity-metadata/` - Campaign/ad set/ad metadata
- `GET /api/v1/meta/entity-insights/` - Performance insights
- `GET /api/v1/meta/creatives/` - Creative assets
- `GET /api/v1/meta/assets/` - Asset management
- `GET /api/v1/meta/sync-logs/` - Sync history

### Google Ads Endpoints

- `GET /api/v1/google/` - Access token management
- `GET /api/v1/google/entity-metadata/` - Campaign/ad group metadata
- `GET /api/v1/google/entity-insights/` - Performance insights

### WebSocket

- `WS /ws` - Real-time sync status updates

## 🔄 Data Synchronization

### Automated Sync Process

1. **Scheduler Initialization**: APScheduler starts with configured cron schedule
2. **Integration Discovery**: Fetches active integrations from database
3. **Platform Processing**: Processes each platform sequentially
4. **Entity Processing**: For each integration:
   - Fetches active identities/accounts
   - Retrieves entity metadata (campaigns, ad sets, ads)
   - Collects performance insights
   - Downloads and processes creative assets
   - Updates sync logs
5. **Status Updates**: Real-time WebSocket notifications
6. **Error Handling**: Comprehensive error logging and status tracking

### Manual Sync Triggers

- Single integration sync
- All integrations sync
- Organization-specific sync scheduling

## 🗄️ Database Schema

### Core Collections

- **integrations**: Platform connection configurations
- **entities**: Campaign/ad set/ad definitions
- **entity_data**: Metadata for all entities
- **insights_data**: Performance metrics and analytics
- **creatives**: Creative asset information
- **assets**: Image, video, and carousel assets
- **sync_logs**: Sync operation history
- **platforms**: Supported platform configurations

### Key Models

- **Integration**: Platform connections with tokens and sync status
- **Entity**: Hierarchical structure (campaign → ad set → ad)
- **EntityMetadata**: Platform-specific entity data
- **EntityInsights**: Performance metrics and KPIs
- **Creative**: Creative asset metadata and content
- **SyncLog**: Audit trail for all sync operations

## 🔧 Configuration

### Environment Variables

The application uses environment variables for configuration, with support for AWS Secrets Manager in production environments.

### Scheduler Configuration

- **Default Schedule**: 2:00 AM daily
- **Custom Schedules**: Per-organization scheduling support
- **Job Management**: Automatic job lifecycle management

### CORS Configuration

Configured for development and production environments with appropriate origin allowlists.

## 🚨 Error Handling

- Comprehensive logging with Logtail integration
- Graceful error handling with status updates
- WebSocket error notifications
- Database transaction rollback on failures
- Retry mechanisms for API failures

## 📊 Monitoring & Logging

- **Structured Logging**: JSON-formatted logs with Logtail
- **WebSocket Monitoring**: Real-time sync status updates
- **Performance Metrics**: Sync duration and success rates
- **Error Tracking**: Detailed error logging with stack traces

## 🔐 Security

- **JWT Authentication**: Secure token-based authentication
- **AWS Secrets Manager**: Secure credential management
- **CORS Configuration**: Proper cross-origin resource sharing
- **Input Validation**: Pydantic schema validation

## 🚀 Deployment

### Docker Deployment

The application is containerized with:

- Python 3.12 slim base image
- AWS CLI and jq for secrets management
- Health checks and graceful shutdown
- Environment-based configuration

### AWS Integration

- Secrets Manager for credential storage
- Environment variable substitution
- Cloud-native deployment ready

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

[Add your license information here]

## 🆘 Support

For support and questions:

- Create an issue in the repository
- Contact the development team
- Check the API documentation at `/docs` when running locally

---

**Note**: This service requires proper API credentials and permissions for Meta/Facebook Ads and Google Ads platforms. Ensure all necessary API access is configured before deployment.

CICD Test
