from fastapi import APIRouter
from backend.services.anomaly_service import detect_anomalies
from backend.services.insights_service import generate_business_insights
from backend.services.analytics_service import (
    get_total_sales,
    get_sales_by_category,
    get_sales_by_region,
    get_monthly_sales,
    get_sales_by_subcategory,
    get_product_performance,
    get_worst_performing_products
)
from backend.services.cache_service import (
    get_or_set_cache,
    get_cache_status
)

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/summary")
def total_sales():
    return get_or_set_cache("analytics:v1:summary", get_total_sales)


@router.get("/category")
def sales_by_category():
    return get_or_set_cache("analytics:v1:category", get_sales_by_category)


@router.get("/region")
def sales_by_region():
    return get_or_set_cache("analytics:v1:region", get_sales_by_region)


@router.get("/monthly")
def monthly_sales():
    return get_or_set_cache("analytics:v1:monthly", get_monthly_sales)


@router.get("/subcategory")
def sales_by_subcategory():
    return get_or_set_cache("analytics:v1:subcategory", get_sales_by_subcategory)


@router.get("/top-products")
def top_products():
    return get_or_set_cache("analytics:v1:top-products", get_product_performance)


@router.get("/worst-products")
def worst_products():
    return get_or_set_cache("analytics:v1:worst-products", get_worst_performing_products)


@router.get("/anomalies")
def monthly_anomalies():
    return get_or_set_cache("analytics:v1:anomalies", detect_anomalies)


@router.get("/insights")
def business_insights():
    return get_or_set_cache("analytics:v1:insights", generate_business_insights)


@router.get("/cache-status")
def cache_status():
    return get_cache_status()
