from django.urls import path
from health_nest.views.version_1 import (
    InsuranceConfigurationAPIView,
    InsurancePlanDetailsAPIView,
    InsuranceConfigFilter,
    CompanyConfigurationsAPIView,
    WalletConfigurationAPIView,
    InsuranceTypeAPIView,
    InsuranceNameAPIView,
    InsurancePlansByInsuranceIDAPIView,
    CompanyByInsuranceAPIView,
    CustomerConfigurationsAPIView,
    PlanConfigurationsAPIView,
    WalletConfigurationAPIView,
    RechargeWalletAPIView,
    WalletTransactionExportAPIView,
    GroupHealthDetailsAPIView,
    BulkGroupHealthUploadAPIView,
    RelationshipDetailsAPIView,
    FamilyCombinationDetailsAPIView,
    InsuranceCompanyDropdown,
    CustomerDropdown,
    PlanDropdown,
    TransactionHistory
)

urlpatterns = [

    # Company Configuration
    path('company-configuration/', CompanyConfigurationsAPIView.as_view()),
    path('company-configuration/<int:id>/', CompanyConfigurationsAPIView.as_view()),
    path('InsuranceCompany-Dropdown/', InsuranceCompanyDropdown.as_view()),

    # Customer Configurations
    path('customer-configuration/', CustomerConfigurationsAPIView.as_view()),
    path('customer-configuration/<int:id>/', CustomerConfigurationsAPIView.as_view()),
    path('customer-Dropdown/', CustomerDropdown.as_view()),

    # Plan Configurations
    path('plan-configurations/', PlanConfigurationsAPIView.as_view()),
    path('plan-configurations/<int:id>/', PlanConfigurationsAPIView.as_view()),
    path('plan-Dropdown/', PlanDropdown.as_view()),

    # Wallet Configurations
    path('wallet-configuration/', WalletConfigurationAPIView.as_view()),
    path('wallet-configuration/<int:id>/', WalletConfigurationAPIView.as_view()),

    # Wallet Recharge
    path('recharge-wallet/<int:customer_id>/', RechargeWalletAPIView.as_view()),

    # WalletTransactionExport
    path('wallet-transactionexport/<int:customer_id>/', WalletTransactionExportAPIView.as_view()),
    path('transactionhistory/<int:customer_id>/', TransactionHistory.as_view()),
    path('transactionhistory/', TransactionHistory.as_view()),
    # Child policy Creation
    path('childpolicycreation-manual/', GroupHealthDetailsAPIView.as_view()),
    path('childpolicycreation-manual/<int:id>/', GroupHealthDetailsAPIView.as_view()),

    # Bulk Child policy Creation
    path('childpolicycreation-BulkUpload/', BulkGroupHealthUploadAPIView.as_view()),

    # RelationShip 
    path('Relationship-Details/', RelationshipDetailsAPIView.as_view()),
    path('Relationship-Details/<int:pk>/', RelationshipDetailsAPIView.as_view()),

    #Family Combination
    path('FamilyCombination-Details/', FamilyCombinationDetailsAPIView.as_view()),
    path('FamilyCombination-Details/<int:pk>/', FamilyCombinationDetailsAPIView.as_view()),


    # Insurance Configuration
    path('insurance-configuration/', InsuranceConfigurationAPIView.as_view()),
    path('insurance-configuration/<int:id>/', InsuranceConfigurationAPIView.as_view()),

    # Insurance Name List (Only ID + Name)
    path('insurance-name/', InsuranceNameAPIView.as_view()),

    # Insurance Plans by Insurance ID
    path('insurance-plans/<int:insurance_id>/', InsurancePlansByInsuranceIDAPIView.as_view()),  

    # Company Configuration 
    path('company-name/<int:insurance_id>/', CompanyByInsuranceAPIView.as_view()),
    # Insurance Plans CRUD
    path('insurance-plan/', InsurancePlanDetailsAPIView.as_view()),
    path('insurance-plan/<int:id>/', InsurancePlanDetailsAPIView.as_view()),

    # Filter plans by insurance_config_id
    path('insurance-filter/<int:insurance_config_id>/', InsuranceConfigFilter.as_view(), name='insurance-config-plans'),

    # Insurance Types
    path('insurance-type/', InsuranceTypeAPIView.as_view()),
]
