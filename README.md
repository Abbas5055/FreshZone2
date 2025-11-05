# FreshZone - Smart Shopping & Community Innovation Platform

FreshZone is a next-generation grocery delivery and community innovation platform that combines daily shopping convenience with local impact and user-driven innovation.

## 🚀 Features

### 🛒 Fresh Module - Core Shopping & Delivery
- **Browse & Search**: Intuitive product discovery with advanced filtering
- **Shopping Cart**: Persistent cart with real-time inventory updates
- **Secure Checkout**: Multiple payment methods via Razorpay
- **Order Tracking**: Real-time GPS tracking with status updates
- **Offers & Promotions**: Dynamic pricing and localized deals
- **Delivery Partner Support**: Tipping system and route optimization

### 🌟 Zone Module - Innovation & Community
- **Public Roadmap**: See what's coming and vote on features
- **Beta Testing**: Early access to experimental features
- **Feedback System**: Structured feedback collection and tracking
- **Community Voting**: Influence platform development
- **Charitable Campaigns**: Support local causes with transparent donations

### 👨‍💼 Admin Module - Management & Control
- **Product Management**: Update prices, manage inventory, and control product status
- **Discount Creation**: Create percentage discounts, fixed amount offers, and bulk pricing
- **Flash Sales**: Launch time-limited promotional campaigns with stock limits
- **Inventory Monitoring**: Real-time stock alerts, reorder level management, and inventory tracking
- **Analytics Dashboard**: Comprehensive reports on sales, inventory, and system performance
- **Activity Logging**: Complete audit trail of all administrative actions
- **Bulk Operations**: Mass update products, prices, and inventory levels

## 🛠 Tech Stack

### Backend
- **FastAPI** (Python) - Modern, fast web framework
- **PostgreSQL** - Primary database with optimized schemas
- **Redis** - Caching and session management
- **Firebase Auth** - Secure authentication
- **Razorpay** - Payment processing
- **WebSockets** - Real-time features

### Frontend
- **Flutter** - Cross-platform mobile app
- **Provider/BLoC** - State management
- **Go Router** - Navigation and routing
- **Google Fonts** - Typography
- **Cached Network Images** - Optimized image loading

### Infrastructure
- **Docker Compose** - Container orchestration
- **Nginx** - Reverse proxy and SSL termination
- **Prometheus/Grafana** - Monitoring and dashboards
- **GitHub Actions** - CI/CD pipeline

## 📱 Quick Start

### Prerequisites
- Docker and Docker Compose
- Flutter SDK (for mobile development)
- Node.js (for web development tools)

### 1. Clone Repository
```bash
git clone <repository-url>
cd FreshZone
```

### 2. Environment Setup
```bash
# Copy environment files
cp .env.development.example .env.development
cp .env.production.example .env.production

# Edit environment variables
nano .env.development
```

### 3. Start Development Environment
```bash
# Start all services
docker-compose -f docker-compose.dev.yml up -d

# View logs
docker-compose -f docker-compose.dev.yml logs -f

# Stop services
docker-compose -f docker-compose.dev.yml down
```

### 4. Initialize Database
```bash
# Database is automatically initialized with sample data
# To reset database:
docker-compose -f docker-compose.dev.yml down -v
docker-compose -f docker-compose.dev.yml up -d postgres
```

### 5. Access Services
- **API Documentation**: http://localhost:8000/docs
- **API Health Check**: http://localhost:8000/health
- **Flutter Web App**: http://localhost:3000
- **pgAdmin**: http://localhost:5050 (admin@freshzone.dev / admin123)
- **Redis Commander**: http://localhost:8081

### 6. Flutter Development
```bash
cd mobile/
flutter pub get
flutter run
```

## 🗂 Project Structure

```
FreshZone/
├── mobile/                    # Flutter mobile app
│   ├── lib/
│   │   ├── features/
│   │   │   ├── fresh/        # Shopping module
│   │   │   ├── zone/         # Innovation module
│   │   │   ├── admin/        # Admin management
│   │   │   ├── auth/         # Authentication
│   │   │   └── shared/       # Common components
│   │   └── main.dart
│   ├── assets/
│   └── pubspec.yaml
├── backend/                   # FastAPI backend
│   ├── app/
│   │   ├── api/              # API endpoints
│   │   │   ├── auth/         # Authentication
│   │   │   ├── products/     # Product catalog
│   │   │   ├── admin/        # Admin management
│   │   │   └── zone/         # Innovation module
│   │   ├── models/           # Database models
│   │   ├── services/         # Business logic
│   │   ├── schemas/          # Pydantic schemas
│   │   └── main.py           # Application entry
│   ├── requirements.txt
│   └── Dockerfile.prod
├── database/                  # Database setup
│   ├── init.sql              # Schema and sample data
│   └── migrations/           # Database migrations
├── nginx/                     # Nginx configuration
├── monitoring/                # Prometheus/Grafana configs
├── docker-compose.dev.yml     # Development environment
├── docker-compose.prod.yml    # Production environment
├── .env.development           # Development environment variables
├── .env.production            # Production environment variables
└── README.md
```

## 🔧 Configuration

### Environment Variables

#### Development (.env.development)
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `SECRET_KEY`: JWT signing key
- `FIREBASE_PROJECT_ID`: Firebase project ID
- `RAZORPAY_KEY_ID`: Razorpay test key ID

#### Production (.env.production)
- All development variables plus:
- `SSL_CERT_PATH`: SSL certificate path
- `CORS_ORIGINS`: Allowed CORS origins
- `GRAFANA_PASSWORD`: Grafana admin password

### Firebase Setup
1. Create Firebase project at https://console.firebase.google.com
2. Enable Authentication (Phone/Email)
3. Download service account key
4. Add `FIREBASE_SERVICE_ACCOUNT_KEY` to environment

### Razorpay Setup
1. Create Razorpay account at https://razorpay.com
2. Get test API keys for development
3. Configure webhooks for production

## 🚀 Deployment

### Development
```bash
docker-compose -f docker-compose.dev.yml up -d
```

### Production
```bash
# Configure production environment variables
cp .env.production.example .env.production
# Edit .env.production with actual values

# Deploy production stack
docker-compose -f docker-compose.prod.yml up -d

# Scale backend if needed
docker-compose -f docker-compose.prod.yml up -d --scale backend=3
```

### SSL/HTTPS Setup
1. Obtain SSL certificates (Let's Encrypt recommended)
2. Place certificates in `nginx/ssl/`
3. Update `.env.production` with SSL paths
4. Restart Nginx container

## 📊 Monitoring

### Grafana Dashboards
- **System Overview**: CPU, Memory, Disk usage
- **Application Metrics**: API response times, error rates
- **Database Performance**: Query performance, connections
- **Business Metrics**: Order volumes, user activity

Access: http://your-domain:3001 (admin / your_grafana_password)

### Prometheus Metrics
- **Backend**: `/metrics` endpoint
- **Node Exporter**: System metrics on port 9100
- **Redis Exporter**: Redis metrics on port 9121
- **Postgres Exporter**: Database metrics on port 9187

## 🧪 Testing

### Backend Tests
```bash
cd backend/
pytest tests/ -v
```

### Flutter Tests
```bash
cd mobile/
flutter test
```

### Integration Tests
```bash
cd mobile/
flutter test integration_test/
```

### Load Testing
```bash
# Use tools like k6 or Artillery for API load testing
```

## 🔒 Security

### Authentication Flow
1. User authenticates with Firebase (Phone/Email)
2. Firebase ID token sent to backend
3. Backend verifies token and issues JWT
4. JWT used for subsequent API requests

### Security Features
- Input validation and sanitization
- SQL injection prevention
- XSS protection
- CORS configuration
- Rate limiting
- Secure headers (HSTS, CSP)
- Encrypted data storage

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

### Development Guidelines
- Follow existing code style and patterns
- Write tests for new features
- Update documentation
- Use conventional commit messages
- Ensure all tests pass before PR

## 📝 API Documentation

### Authentication Endpoints
- `POST /api/auth/firebase` - Firebase authentication
- `GET /api/auth/me` - Get current user
- `PUT /api/auth/profile` - Update profile
- `POST /api/auth/logout` - Logout

### Product Endpoints
- `GET /api/products` - List products with filters
- `GET /api/products/{id}` - Get product details
- `GET /api/categories` - List categories
- `GET /api/cart` - Get shopping cart
- `POST /api/cart` - Add item to cart

### Admin Endpoints
- `GET /api/admin/dashboard` - Get admin dashboard data
- `GET /api/admin/products` - List products with admin info
- `PUT /api/admin/products/{id}/price` - Update product price
- `PUT /api/admin/products/{id}/stock` - Update product stock
- `PUT /api/admin/products/bulk-update` - Bulk update products
- `POST /api/admin/discounts` - Create discount
- `PUT /api/admin/discounts/{id}` - Update discount
- `GET /api/admin/discounts` - List discounts
- `POST /api/admin/flash-sales` - Create flash sale
- `GET /api/admin/flash-sales` - List flash sales
- `GET /api/admin/stock-alerts` - Get stock alerts
- `PUT /api/admin/stock-alerts/{id}/resolve` - Resolve stock alert
- `GET /api/admin/activity-logs` - Get activity logs
- `GET /api/admin/inventory-report` - Get inventory report

### Full API Documentation
Visit http://localhost:8000/docs for interactive API documentation.

## 🐛 Troubleshooting

### Common Issues

#### Database Connection Failed
```bash
# Check PostgreSQL container status
docker-compose -f docker-compose.dev.yml ps postgres

# View PostgreSQL logs
docker-compose -f docker-compose.dev.yml logs postgres
```

#### Redis Connection Failed
```bash
# Check Redis container
docker-compose -f docker-compose.dev.yml ps redis

# Test Redis connection
docker-compose -f docker-compose.dev.yml exec redis redis-cli ping
```

#### Flutter Build Issues
```bash
# Clean Flutter cache
flutter clean
flutter pub get

# Check Flutter doctor
flutter doctor -v
```

### Logs and Debugging
```bash
# View all logs
docker-compose -f docker-compose.dev.yml logs -f

# View specific service logs
docker-compose -f docker-compose.dev.yml logs -f backend

# Access container shell
docker-compose -f docker-compose.dev.yml exec backend bash
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 📞 Support

For support and questions:
- Create an issue in the repository
- Email: support@freshzone.com
- Documentation: https://docs.freshzone.com

## 🗺 Roadmap

See the [Zone module](mobile/lib/features/zone/) for upcoming features and community-driven innovation plans.

---

**Built with ❤️ by the FreshZone team**
