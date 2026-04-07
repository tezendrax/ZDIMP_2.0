# 🎯 ZDIMP Demo Guide - Cost-Effective Real-Time Migration

## 🚀 Quick Start

### Option 1: Automated Setup (Recommended)
```bash
python run_demo.py
```

### Option 2: Manual Setup
```bash
# Install requirements
pip install -r requirements_demo.txt

# Run the demo
python -m uvicorn src.demo_api:app --host 0.0.0.0 --port 8000
```

## 🌐 Access Points

- **Main Demo**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 🎯 Demo Features

### Real-Time Data Migration
- **Source Database**: SQLite with 1,000 users, 5,000 orders, 100 products
- **Target Database**: SQLite (simulated target)
- **Live Migration**: Real-time data transfer with progress tracking
- **Performance Metrics**: Records/second, CPU, memory, network I/O

### Free API Data Sources
- **Weather Data**: Real-time weather from OpenWeatherMap
- **Crypto Prices**: Live cryptocurrency prices from CoinGecko
- **Tech News**: Latest technology news from NewsAPI
- **System Metrics**: Live CPU, memory, disk, network monitoring

### Interactive Dashboard
- **Real-Time Charts**: Progress and performance visualization
- **WebSocket Updates**: Live data streaming
- **Migration Controls**: Start, stop, reset functionality
- **Database Statistics**: Source vs target comparison

## 🔧 Demo Controls

### Start Migration
1. Select source and target database types
2. Choose migration strategy (demo, realtime, batch)
3. Click "Start Migration"
4. Watch real-time progress and metrics

### Monitor Progress
- **Progress Bar**: Visual migration completion percentage
- **Charts**: Historical progress and performance data
- **Logs**: Real-time migration events and status
- **Metrics**: Live system performance indicators

### Stop/Reset
- **Stop Migration**: Halt current migration process
- **Reset Demo**: Clear all data and restart

## 📊 Real-Time Data Sources

### Weather API (Free Tier)
- **Provider**: OpenWeatherMap
- **Data**: Temperature, humidity, conditions
- **Update**: Every 5 seconds
- **Cost**: Free (1000 calls/day)

### Cryptocurrency API (Free)
- **Provider**: CoinGecko
- **Data**: Bitcoin, Ethereum, Cardano prices
- **Update**: Every 5 seconds
- **Cost**: Free (unlimited)

### News API (Free Tier)
- **Provider**: NewsAPI
- **Data**: Technology news headlines
- **Update**: Every 5 seconds
- **Cost**: Free (1000 calls/day)

## 🗄️ Database Schema

### Users Table
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    name TEXT,
    email TEXT,
    age INTEGER,
    city TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

### Orders Table
```sql
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    product_name TEXT,
    price DECIMAL(10,2),
    quantity INTEGER,
    order_date TIMESTAMP,
    status TEXT
);
```

### Products Table
```sql
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT,
    category TEXT,
    price DECIMAL(10,2),
    stock_quantity INTEGER,
    created_at TIMESTAMP
);
```

## 📈 Performance Metrics

### Migration Metrics
- **Throughput**: Records per second
- **Latency**: Replication lag in seconds
- **Error Rate**: Failed operations percentage
- **Progress**: Completion percentage

### System Metrics
- **CPU Usage**: Real-time processor utilization
- **Memory Usage**: RAM consumption
- **Network I/O**: Data transfer rates
- **Disk I/O**: Storage operations per second

## 🔄 Migration Strategies

### Demo Migration
- **Duration**: 5 minutes
- **Speed**: 150 records/second
- **Features**: Simulated errors, warnings, progress updates
- **Use Case**: Demonstration and testing

### Real-time Sync
- **Duration**: Continuous
- **Speed**: 200 records/second
- **Features**: Live data synchronization
- **Use Case**: Production-like simulation

### Batch Processing
- **Duration**: 10 minutes
- **Speed**: 100 records/second
- **Features**: Bulk data transfer
- **Use Case**: Large dataset migration

## 🛠️ Technical Stack

### Backend
- **FastAPI**: Modern async web framework
- **SQLite**: Lightweight database
- **WebSockets**: Real-time communication
- **asyncio**: Asynchronous programming

### Frontend
- **HTML5**: Modern web standards
- **Tailwind CSS**: Utility-first styling
- **Chart.js**: Data visualization
- **JavaScript**: Interactive functionality

### Data Sources
- **Faker**: Realistic test data generation
- **Free APIs**: Weather, crypto, news
- **psutil**: System monitoring
- **pandas**: Data processing

## 💰 Cost Comparison

### AWS DMS (Expensive)
- **DMS Instance**: $0.115/hour
- **Data Transfer**: $0.09/GB
- **Storage**: $0.10/GB/month
- **Total for 1 night**: ~$50-100

### ZDIMP Demo (Free)
- **SQLite**: Free
- **Free APIs**: Free tiers
- **Local Processing**: Free
- **Total Cost**: $0

## 🎯 Demo Scenarios

### Scenario 1: Basic Migration
1. Start with default settings
2. Watch real-time progress
3. Observe system metrics
4. Complete in 5 minutes

### Scenario 2: Performance Testing
1. Start migration
2. Monitor CPU/memory usage
3. Check throughput metrics
4. Analyze performance charts

### Scenario 3: Error Handling
1. Start migration
2. Observe occasional errors/warnings
3. See system recovery
4. Monitor error rates

### Scenario 4: Real-time Data
1. Start migration
2. Watch weather updates
3. Monitor crypto prices
4. Read tech news

## 🔧 Troubleshooting

### Common Issues

#### Port 8000 Already in Use
```bash
# Use different port
python -m uvicorn src.demo_api:app --host 0.0.0.0 --port 8001
```

#### Database Connection Error
```bash
# Reset demo databases
curl -X POST http://localhost:8000/api/v1/demo/initialize
```

#### WebSocket Connection Failed
- Check if port 8000 is accessible
- Ensure no firewall blocking
- Try refreshing the page

### Performance Issues

#### High CPU Usage
- Reduce update frequency
- Close other applications
- Use smaller datasets

#### Memory Issues
- Restart the demo
- Clear browser cache
- Reduce chart data points

## 📚 API Endpoints

### Migration Control
- `POST /api/v1/demo/migrations/start` - Start migration
- `GET /api/v1/demo/migrations/{id}/status` - Get status
- `POST /api/v1/demo/migrations/{id}/stop` - Stop migration

### Data Sources
- `GET /api/v1/demo/real-time-data` - Get live data
- `GET /api/v1/demo/database/stats` - Database statistics
- `GET /api/v1/demo/metrics` - System metrics

### WebSocket
- `ws://localhost:8000/ws/real-time` - Real-time updates
- `ws://localhost:8000/ws/migration/{id}` - Migration updates

## 🎉 Success Indicators

### Migration Success
- ✅ Progress reaches 100%
- ✅ All records migrated
- ✅ No critical errors
- ✅ Performance within limits

### System Health
- ✅ CPU usage < 80%
- ✅ Memory usage < 90%
- ✅ No connection errors
- ✅ Real-time updates working

## 🚀 Next Steps

### For Judges
1. **Start Demo**: Run `python run_demo.py`
2. **Open Dashboard**: Navigate to http://localhost:8000
3. **Start Migration**: Click "Start Migration"
4. **Observe**: Watch real-time progress and metrics
5. **Explore**: Try different strategies and settings

### For Developers
1. **Extend APIs**: Add more data sources
2. **Customize UI**: Modify dashboard design
3. **Add Features**: Implement new migration strategies
4. **Scale Up**: Add more complex scenarios

## 📞 Support

### Quick Help
- **Health Check**: http://localhost:8000/health
- **API Docs**: http://localhost:8000/docs
- **Logs**: Check console output

### Common Commands
```bash
# Check if demo is running
curl http://localhost:8000/health

# Get database stats
curl http://localhost:8000/api/v1/demo/database/stats

# Get real-time data
curl http://localhost:8000/api/v1/demo/real-time-data
```

**Your cost-effective, real-time migration demo is ready! 🎊**
