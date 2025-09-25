#!/bin/bash

# Production TechDoc Rollback Script
# This script reverts all changes made during the production migration

echo "🔄 Rolling back production TechDoc to previous state..."

# Restore backup files
echo "📁 Restoring settings.py..."
cp techdoc/settings.py.backup techdoc/settings.py

echo "📁 Restoring Vietnamese translator..."
cp static/js/vietnamese_translator.js.backup static/js/vietnamese_translator.js

echo "📁 Restoring templates directory..."
rm -rf templates
mv templates_backup templates

# Remove UNFOLD template overrides if they exist
echo "🗑️ Removing UNFOLD template overrides..."
rm -f templates/unfold/helpers/navigation_header.html
rm -f templates/unfold/helpers/site_logo.html
rmdir -p templates/unfold/helpers 2>/dev/null || true

echo "✅ Rollback completed successfully!"
echo "🔄 Please restart your Django application to apply changes."