const mongoose = require('mongoose');

const businessSchema = new mongoose.Schema({
  fullName: {
    type: String,
    required: [true, 'Full name is required'],
    trim: true,
    minlength: [2, 'Full name must be at least 2 characters'],
    maxlength: [50, 'Full name cannot exceed 50 characters']
  },
  businessName: {
    type: String,
    required: [true, 'Business name is required'],
    unique: true,
    trim: true,
    minlength: [2, 'Business name must be at least 2 characters'],
    maxlength: [100, 'Business name cannot exceed 100 characters']
  },
  email: {
    type: String,
    required: [true, 'Email is required'],
    unique: true,
    lowercase: true,
    trim: true,
    match: [/^\w+([.-]?\w+)*@\w+([.-]?\w+)*(\.\w{2,3})+$/, 'Please provide a valid email']
  },
  phone: {
    type: String,
    trim: true,
    match: [/^\+?[\d\s-]{10,}$/, 'Please provide a valid phone number']
  },
  category: {
    type: String,
    required: [true, 'Business category is required'],
    enum: ['Retail & E-commerce', 'Technology / SaaS', 'Food & Beverage', 'Health & Wellness', 'Real Estate', 'Marketing & Agency', 'Education / Training', 'Manufacturing', 'Other']
  },
  yearEstablished: {
    type: Number,
    min: [1800, 'Year must be after 1800'],
    max: [new Date().getFullYear(), 'Year cannot be in the future']
  },
  operatingHours: {
    type: String,
    required: [true, 'Operating hours are required'],
    trim: true
  },
  location: {
    type: String,
    trim: true,
    maxlength: [200, 'Location cannot exceed 200 characters']
  },
  bio: {
    type: String,
    trim: true,
    maxlength: [1000, 'Bio cannot exceed 1000 characters']
  },
  password: {
    type: String,
    required: [true, 'Password is required'],
    minlength: [6, 'Password must be at least 6 characters'],
    select: false // Don't return password by default
  },
  services: [{
    id: { type: String, required: true },
    name: { type: String, required: true, trim: true },
    price: { type: Number, required: true, min: 0 },
    duration: { type: Number, min: 0 }
  }],
  isVerified: {
    type: Boolean,
    default: false
  },
  verificationToken: String,
  emailVerificationExpires: Date,
  passwordResetToken: String,
  passwordResetExpires: Date,
  analytics: {
    totalBookings: { type: Number, default: 0 },
    totalRevenue: { type: Number, default: 0 },
    averageRating: { type: Number, default: 0 },
    profileViews: { type: Number, default: 0 }
  },
  createdAt: {
    type: Date,
    default: Date.now
  },
  updatedAt: {
    type: Date,
    default: Date.now
  }
}, {
  timestamps: true // Auto-manage createdAt and updatedAt
});

// Index for faster searches
businessSchema.index({ email: 1 });
businessSchema.index({ businessName: 1 });
businessSchema.index({ category: 1 });

// Virtual for business summary
businessSchema.virtual('summary').get(function() {
  return `${this.businessName} - ${this.category}`;
});

// Method to return public profile (hide sensitive data)
businessSchema.methods.getPublicProfile = function() {
  return {
    id: this._id,
    fullName: this.fullName,
    businessName: this.businessName,
    email: this.email,
    category: this.category,
    operatingHours: this.operatingHours,
    location: this.location,
    bio: this.bio,
    analytics: this.analytics,
    createdAt: this.createdAt
  };
};

module.exports = mongoose.model('Business', businessSchema);