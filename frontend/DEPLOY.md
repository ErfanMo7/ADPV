# Deploying to Netlify

This guide explains how to deploy the frontend to Netlify.

## Option 1: Netlify CLI (Recommended)

1. **Install Netlify CLI** (if not already installed):
   ```bash
   npm install -g netlify-cli
   ```

2. **Login to Netlify**:
   ```bash
   netlify login
   ```

3. **Navigate to the frontend directory**:
   ```bash
   cd frontend
   ```

4. **Build the project**:
   ```bash
   npm run build
   ```

5. **Deploy**:
   ```bash
   netlify deploy --prod
   ```
   
   Or for a draft deployment first:
   ```bash
   netlify deploy
   ```

## Option 2: Netlify Web UI (Drag & Drop)

1. **Build the project**:
   ```bash
   cd frontend
   npm run build
   ```

2. **Go to [Netlify Drop](https://app.netlify.com/drop)**

3. **Drag and drop the `dist` folder** onto the Netlify interface

4. Your site will be live in seconds!

## Option 3: Git Integration (Continuous Deployment)

1. **Push your code to GitHub/GitLab/Bitbucket**

2. **Go to [Netlify](https://app.netlify.com/)**

3. **Click "Add new site" → "Import an existing project"**

4. **Connect your Git repository**

5. **Configure build settings**:
   - Build command: `npm run build`
   - Publish directory: `dist`
   - Base directory: `frontend` (if your repo root is the parent directory)

6. **Click "Deploy site"**

Netlify will automatically deploy on every push to your main branch!

## Configuration

The `netlify.toml` file is already configured with:
- Build command: `npm run build`
- Publish directory: `dist`
- SPA redirects (all routes → index.html)

## Environment Variables

If you need to set environment variables (e.g., API endpoints), you can:
- Set them in Netlify UI: Site settings → Environment variables
- Or add them to `netlify.toml` under `[build.environment]`







