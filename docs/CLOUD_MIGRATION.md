# Cloud Migration Guide

To migrate the FoodBridge application to production, change the following environment variables:

1. **Database**: Use Supabase.
   - Create a project in Supabase.
   - Enable PostGIS in database extensions.
   - Set `DATABASE_URL` in Railway variables to the Supabase connection string.
2. **Redis**: Use Upstash.
   - Create a serverless Redis DB.
   - Set `REDIS_URL` in Railway to the Upstash rediss:// string.
3. **Storage**: Use Cloudflare R2.
   - Create a bucket and credentials.
   - Provide `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_ENDPOINT_URL`.
4. **Email**: Use SendGrid or any SMTP.
   - Set `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`.
   - Provide `EMAIL_HOST`, credentials, and ports.

Deploy using `railway up` directly from the connected GitHub repository.
