const mongoose = require('mongoose');
const Business = require('../models/Business');

mongoose.connect('mongodb://localhost:27017/smartqueue', { useNewUrlParser: true, useUnifiedTopology: true })
  .then(async () => {
    const b = await Business.findOne({ businessName: 'loyal estate' });
    console.log(b);
    process.exit(0);
  })
  .catch(err => {
    console.log('Error:', err);
    process.exit(1);
  });
