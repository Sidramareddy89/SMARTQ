const express = require('express');
const mongoose = require('mongoose');
const cors = require('cors');
const dotenv = require('dotenv');
const { MongoMemoryServer } = require('mongodb-memory-server');
const path = require('path');

// Load environment variables
dotenv.config();

// Import routes
const businessRoutes = require('./routes/businessRoutes');
const customerRoutes = require('./routes/customerRoutes');
const bookingRoutes = require('./routes/bookingRoutes');

// Initialize express
const app = express();

// Middleware
app.use(cors({
  origin: '*',
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization']
}));
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Request logging middleware
app.use((req, res, next) => {
  console.log(`${new Date().toISOString()} - ${req.method} ${req.path}`);
  next();
});

// Serve static frontend files
app.use(express.static(path.join(__dirname, 'floral', 'USSR.html')));
app.use('/main', express.static(path.join(__dirname, 'main')));

// Redirect root to main frontend page
app.get('/', (req, res) => {
  res.redirect('/index.html');
});

// Backward compatibility: redirect udvb.html to index.html
app.get('/udvb.html', (req, res) => {
  res.redirect('/index.html');
});

// Routes
app.use('/api/business', businessRoutes);
app.use('/api/customer', customerRoutes);
app.use('/api/booking', bookingRoutes);

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({
    status: 'OK',
    timestamp: new Date().toISOString(),
    uptime: process.uptime()
  });
});

// Root endpoint API Info
app.get('/api', (req, res) => {
  res.json({
    message: 'Smart Queue API is running',
    version: '1.0.0'
  });
});

// Error handling middleware
app.use((err, req, res, next) => {
  console.error('Error:', err.stack);
  res.status(500).json({
    success: false,
    message: 'Something went wrong on the server',
    error: process.env.NODE_ENV === 'development' ? err.message : undefined
  });
});

// Connect to MongoDB
const connectDB = async () => {
  try {
    let mongoUri = process.env.MONGODB_URI;
    
    // If no MONGODB_URI is provided, start a local in-memory MongoDB!
    if (!mongoUri) {
      console.log('🔄 No MONGODB_URI provided. Starting in-memory MongoDB for development...');
      const mongoServer = await MongoMemoryServer.create();
      mongoUri = mongoServer.getUri();
      console.log(`✅ In-memory MongoDB started at: ${mongoUri}`);
    }

    await mongoose.connect(mongoUri, {
      useNewUrlParser: true,
      useUnifiedTopology: true,
    });
    console.log('✅ MongoDB Connected Successfully');
  } catch (error) {
    console.error('❌ MongoDB Connection Failed:', error.message);
    process.exit(1);
  }
};

// Seed demo businesses so the customer portal always has bookable businesses
const seedDemoData = async () => {
  const Business = require('./models/Business');
  const bcrypt = require('bcryptjs');

  try {
    const count = await Business.countDocuments();
    if (count > 0) {
      console.log(`📦 ${count} business(es) already in DB — skipping seed.`);
      return;
    }

    const salt = await bcrypt.genSalt(10);
    const hashedPassword = await bcrypt.hash('demo1234', salt);

    const demoBusinesses = [
      {
        fullName: 'Priya Sharma',
        businessName: 'Aroma Thai Spa',
        email: 'aroma@demo.com',
        phone: '+91 9876543210',
        category: 'Health & Wellness',
        operatingHours: '9:00 AM - 9:00 PM',
        location: 'Indiranagar, Bengaluru',
        bio: 'Premium Thai spa offering authentic massage therapies.',
        password: hashedPassword,
        isVerified: true,
        services: [
          { id: 's1', name: 'Thai Massage', price: 1500, duration: 60 },
          { id: 's2', name: 'Foot Reflexology', price: 800, duration: 40 },
          { id: 's3', name: 'Aromatherapy', price: 1200, duration: 50 }
        ]
      },
      {
        fullName: 'Rahul Mehta',
        businessName: 'Urban Cuts Salon',
        email: 'urbancuts@demo.com',
        phone: '+91 9123456789',
        category: 'Health & Wellness',
        operatingHours: '10:00 AM - 8:00 PM',
        location: 'Koramangala, Bengaluru',
        bio: 'Trendy unisex salon with expert stylists.',
        password: hashedPassword,
        isVerified: true,
        services: [
          { id: 's1', name: 'Haircut & Styling', price: 500, duration: 30 },
          { id: 's2', name: 'Hair Color', price: 1500, duration: 90 },
          { id: 's3', name: 'Beard Trim', price: 200, duration: 15 }
        ]
      },
      {
        fullName: 'Anita Desai',
        businessName: 'FitZone Gym',
        email: 'fitzone@demo.com',
        phone: '+91 9988776655',
        category: 'Health & Wellness',
        operatingHours: '5:00 AM - 10:00 PM',
        location: 'HSR Layout, Bengaluru',
        bio: 'State-of-the-art fitness center with personal trainers.',
        password: hashedPassword,
        isVerified: true,
        services: [
          { id: 's1', name: 'Personal Training', price: 2000, duration: 60 },
          { id: 's2', name: 'Group Fitness Class', price: 500, duration: 45 },
          { id: 's3', name: 'Yoga Session', price: 400, duration: 60 }
        ]
      }
    ];

    await Business.insertMany(demoBusinesses);
    console.log(`🌱 Seeded ${demoBusinesses.length} demo businesses into the database.`);
  } catch (error) {
    console.error('⚠️ Demo seed error (non-fatal):', error.message);
  }
};

// Start server
const PORT = process.env.PORT || 5000;

const startServer = async () => {
  await connectDB();
  await seedDemoData();
  
  app.listen(PORT, () => {
    console.log(`🚀 Server running on http://localhost:${PORT}`);
    console.log(`📝 Environment: ${process.env.NODE_ENV || 'development'}`);
    console.log(`🌐 Frontend accessible at: http://localhost:${PORT}/index.html`);
  });
};

startServer();

// Graceful shutdown
process.on('SIGINT', async () => {
  console.log('🛑 Shutting down gracefully...');
  await mongoose.disconnect();
  console.log('❌ Database disconnected');
  process.exit(0);
});