import json
import os
import pandas as pd
from django.http import HttpResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from decimal import Decimal
from rest_framework.views import APIView
from rest_framework.response import Response
from group_health.pagination import CustomPageNumberPagination
from rest_framework import status
from django.shortcuts import get_object_or_404
from django.db import transaction
from health_nest.models import (InsuranceConfiguration, InsurancePlans, InsurancePlanDetails, FamilyConfigurations, CompanyConfigurations, 
                                WalletConfiguration, InsuranceType, PlanPurchaseDeatils, PersonalDetails,CustomerConfigurations,PlanConfigurations,
                                WalletConfiguration,WalletDetails,GroupHealthDetails,NomineeDetails,RelationshipDetails,FamilyCombinationDetails)
from health_nest.serializers.version_1 import (InsuranceConfigurationSerializer, InsurancePlansSerializer, InsurancePlanDetailsSerializer, FamilyConfigurationsSerializer, 
                                               CompanyConfigurationsSerializer, WalletConfigurationsSerializer, InsuranceTypeSerializer, PlanPurchaseDetailsSerializer, 
                                               PersonalDetailsSerializer,CustomerConfigurationsSerializer,PlanConfigurationsSerializer,WalletConfigurationSerializer,
                                               WalletDetailsSerializer,GroupHealthDetailsSerializer,RelationshipDetailsSerializer,FamilyCombinationDetailsSerializer)


class InsuranceConfigurationAPIView(APIView):
    def get(self, request, id=None):
        try:
            tenant_id = request.user.tenant  # Get the tenant ID

            if id:
                try:
                    insurance = InsuranceConfiguration.objects.get(id=id, tenant=tenant_id, is_deleted=False)
                except InsuranceConfiguration.DoesNotExist:
                    return Response({
                        "message": "Insurance not found",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_404_NOT_FOUND)

                data = InsuranceConfigurationSerializer(insurance).data
                data["plans"] = InsurancePlansSerializer(insurance.insurance_plans.all(), many=True).data

                return Response({
                    "message": "Insurance fetched successfully",
                    "success": True,
                    "error": False,
                    "data": data
                }, status=status.HTTP_200_OK)

            # List all
            queryset = InsuranceConfiguration.objects.filter(tenant=tenant_id, is_deleted=False).order_by("-id")

            paginator = CustomPageNumberPagination()
            paginated_qs = paginator.paginate_queryset(queryset, request)

            result = []
            for insurance in paginated_qs:
                insurance_data = InsuranceConfigurationSerializer(insurance).data
                insurance_data["plans"] = InsurancePlansSerializer(insurance.insurance_plans.all(), many=True).data
                result.append(insurance_data)

            return paginator.get_paginated_response(result)

        except Exception as e:
            print(f"Error: {str(e)}")
            return Response({
                "message": "Internal server error",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request):
        try:
            # Ensure the user is authenticated
            if not request.user or not request.user.is_authenticated:
                return Response({
                    "message": "Authentication failed or missing",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_401_UNAUTHORIZED)

            user = request.user.id
            tenant = request.user.tenant
            data = request.data.copy()
            data["tenant"] = tenant
            data["created_by"] = user

            plans_raw = request.data.get("insurance_plans", "[]")

            # Parse insurance plans JSON
            if isinstance(plans_raw, str):
                try:
                    plans_data = json.loads(plans_raw)
                except:
                    return Response({
                        "message": "Invalid insurance_plans format",
                        "success": False,
                        "error": True,
                        "data": "Expecting JSON list of plans"
                    }, status=status.HTTP_400_BAD_REQUEST)
            elif isinstance(plans_raw, list):
                plans_data = plans_raw
            else:
                plans_data = []

            insurance_data = data.copy()
            insurance_data.pop("insurance_plans", None)

            insurance_name = insurance_data.get("insurance_name", "")
            policy_number = insurance_data.get("policy_number", "")

            normalized_name = "".join(insurance_name.lower().split())
            normalized_policy = "".join(policy_number.lower().split())

            # Check for duplicate insurance name
            for existing_name in InsuranceConfiguration.objects.values_list("insurance_name", flat=True):
                if "".join(existing_name.lower().split()) == normalized_name:
                    return Response({
                        "message": "Insurance with this name already exists.",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_400_BAD_REQUEST)

            # Check for duplicate policy number
            for existing_policy in InsuranceConfiguration.objects.values_list("policy_number", flat=True):
                if "".join(existing_policy.lower().split()) == normalized_policy:
                    return Response({
                        "message": "This policy number already exists.",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_400_BAD_REQUEST)

            # Save Insurance Configuration
            serializer = InsuranceConfigurationSerializer(data=insurance_data)
            if not serializer.is_valid():
                return Response({
                    "message": "Invalid Insurance Configuration data",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_400_BAD_REQUEST)

            with transaction.atomic():
                insurance_config = serializer.save()

                # Save nested insurance plans
                for plan in plans_data:
                    plan_serializer = InsurancePlansSerializer(data={
                        "insurance_configuration": insurance_config.id,
                        "plan_name": plan.get("plan_name")
                    })
                    if plan_serializer.is_valid():
                        plan_serializer.save()
                    else:
                        return Response({
                            "message": "Failed to save insurance plan",
                            "success": False,
                            "error": True,
                            "data": None
                        }, status=status.HTTP_400_BAD_REQUEST)

                return Response({
                    "message": "Insurance configuration and plans created successfully",
                    "success": True,
                    "error": False,
                    "data": {
                        "insurance_config_id": insurance_config.id
                    }
                }, status=status.HTTP_201_CREATED)

        except Exception as e:
            print(f"Error occurred: {str(e)}")
            return Response({
                "message": "Something went wrong while creating insurance configuration",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_400_BAD_REQUEST)
    
    def put(self, request, id):
        try:
            insurance = InsuranceConfiguration.objects.filter(id=id).first()
            if not insurance:
                return Response({
                    "message": "InsuranceConfiguration not found",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

            insurance_data = request.data.copy()
            new_logo = request.FILES.get("insurance_logo")  #  Corrected key

            insurance_name = request.data.get("insurance_name", "")
            policy_number = request.data.get("policy_number", "")

            # Normalize inputs
            normalized_name = "".join(insurance_name.lower().split())
            normalized_policy = "".join(policy_number.lower().split())

            # Check for duplicate insurance_name
            for existing_name in InsuranceConfiguration.objects.exclude(id=id).values_list("insurance_name", flat=True):
                if "".join(existing_name.lower().split()) == normalized_name:
                    return Response({
                        "message": "Insurance with this name already exists",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_400_BAD_REQUEST)

            # Check for duplicate policy_number
            for existing_policy in InsuranceConfiguration.objects.exclude(id=id).values_list("policy_number", flat=True):
                if "".join(existing_policy.lower().split()) == normalized_policy:
                    return Response({
                        "message": "Insurance with this policy number already exists",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_400_BAD_REQUEST)

            # Handle new logo file
            if new_logo:
                if insurance.insurance_logo and os.path.isfile(insurance.insurance_logo.path):
                    os.remove(insurance.insurance_logo.path)
                insurance_data['insurance_logo'] = new_logo

            # Handle plans update
            plans_raw = request.data.get("insurance_plans")  #  Corrected key
            plans_data = json.loads(plans_raw) if isinstance(plans_raw, str) else plans_raw

            serializer = InsuranceConfigurationSerializer(insurance, data=insurance_data, partial=True)
            if serializer.is_valid():
                with transaction.atomic():
                    serializer.save()

                    # Clear and re-create plans
                    if plans_data:
                        insurance.insurance_plans.all().delete()
                        for plan in plans_data:
                            InsurancePlans.objects.create(
                                insurance_configuration=insurance,
                                plan_name=plan.get("plan_name")
                            )

                    return Response({
                        "message": "InsuranceConfiguration updated successfully",
                        "success": True,
                        "error": False
                    }, status=status.HTTP_200_OK)

            return Response({
                "message": "Validation failed",
                "success": False,
                "error": True,
                "data": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "details": str(e),
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    def delete(self, request, id):
        try:
            configuration = InsuranceConfiguration.objects.get(id=id)
            configuration.is_deleted = True
            configuration.save()

            return Response({
                "message": "InsuranceConfiguration deleted successfully",
                "success": True,
                "error": False,
                "data": None
            }, status=status.HTTP_200_OK)

        except InsuranceConfiguration.DoesNotExist:
            return Response({
                "message": "InsuranceConfiguration not found",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "data": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class InsurancePlanDetailsAPIView(APIView):
    def get(self, request, id=None):
        try:
            tenant_id = request.user.tenant

            if id:
                plan = InsurancePlanDetails.objects.filter(id=id, is_deleted=False).first()
                if not plan:
                    return Response({
                        "message": "Insurance plan not found",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_404_NOT_FOUND)

                data = InsurancePlanDetailsSerializer(plan).data
                return Response({
                    "message": "Insurance plan fetched successfully",
                    "success": True,
                    "error": False,
                    "data": data
                }, status=status.HTTP_200_OK)

            plans = InsurancePlanDetails.objects.filter(tenant=tenant_id, is_deleted=False).order_by('-id')
            paginator = CustomPageNumberPagination()
            paginated_qs = paginator.paginate_queryset(plans, request)
            serializer = InsurancePlanDetailsSerializer(paginated_qs, many=True)
            return paginator.get_paginated_response(serializer.data)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            user_id = request.user.id
            tenant = request.user.tenant

            # Step 1: Copy & inject `created_by` into the plan data
            plan_data = request.data.copy()
            plan_data.pop("family_configurations", None)
            plan_data["tenant"] = tenant
            plan_data["created_by"] = user_id  #  inject here

            # Step 2: Parse family_configurations
            family_data_raw = request.data.get("family_configurations", "[]")

            if isinstance(family_data_raw, str):
                try:
                    family_data = json.loads(family_data_raw)
                except:
                    return Response({
                        "message": "Invalid family_configurations format",
                        "success": False,
                        "data": None,
                    }, status=status.HTTP_400_BAD_REQUEST)
            else:
                family_data = family_data_raw

            # Step 3: Main serializer
            serializer = InsurancePlanDetailsSerializer(data=plan_data)
            if serializer.is_valid():
                with transaction.atomic():
                    plan = serializer.save()

                    # Step 4: Save each family config
                    for fam in family_data:
                        fam['insurance_plan_details'] = plan.id
                        fam_serializer = FamilyConfigurationsSerializer(data=fam)
                        if fam_serializer.is_valid():
                            fam_serializer.save()
                        else:
                            return Response({
                                "message": "Invalid family config",
                                "success": False,
                                "data": None,
                                "errors": fam_serializer.errors,
                            }, status=status.HTTP_400_BAD_REQUEST)

                    return Response({
                        "message": "Plans created successfully",
                        "success": True,
                        "data": {"plan_id": plan.id}
                    }, status=status.HTTP_201_CREATED)

            return Response({
                "message": "Invalid plan data",
                "success": False,
                "data": None
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            print("Error in plan creation:", str(e))
            return Response({
                "message": "Error occurred",
                "success": False,
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request, id):
        try:
            try:
                plan = InsurancePlanDetails.objects.get(id=id)
            except InsurancePlanDetails.DoesNotExist:
                return Response({
                    "message": "Insurance Plan not found",
                    "success": False,
                    "error": "Invalid plan ID"
                }, status=status.HTTP_404_NOT_FOUND)

            family_data = request.data.pop('family_configurations', [])

            serializer = InsurancePlanDetailsSerializer(plan, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()

                # Delete existing families
                FamilyConfigurations.objects.filter(insurance_plan_details=plan).delete()

                # Create new families
                for fam in family_data:
                    fam_data = {**fam, 'insurance_plan_details': plan.id}
                    fam_serializer = FamilyConfigurationsSerializer(data=fam_data)
                    if fam_serializer.is_valid():
                        fam_serializer.save()
                    else:
                        return Response({
                            "message": "Invalid family configuration",
                            "success": False,
                            "error": None
                        }, status=status.HTTP_400_BAD_REQUEST)

                return Response({
                    "message": "Plans updated successfully",
                    "success": True,
                    "error": None
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    "message": "Invalid insurance plan data",
                    "success": False,
                    "error": None
                }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            print(e)
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, id):
        try:
            plan = InsurancePlanDetails.objects.get(id=id)
            plan.is_deleted = True
            plan.save()
            return Response({"message": "Deleted successfully", "success": True, "error": False}, status=status.HTTP_200_OK)
        except InsurancePlanDetails.DoesNotExist:
            return Response({"message": "Not found", "success": False, "error": True}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"message": "Error occurred", "success": False, "error": True}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class InsuranceConfigFilter(APIView):
    def get(self, request, insurance_config_id):
        try:
            tenant_id = request.user.tenant
            # Get all plan details where insurance_configuration matches and is not deleted
            plan_details = InsurancePlanDetails.objects.filter(
                tenant=tenant_id,
                insurance_configuration_id=insurance_config_id,
                is_deleted=False
            )

            serializer = InsurancePlanDetailsSerializer(plan_details, many=True)
            return Response({
                "message": "Data fetched successfully",
                "success": True,
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CompanyConfigurationsAPIView(APIView):

    def get(self, request, id=None):
        try:
            # tenant_id = request.user.tenant
            tenant_id = 1

            if id:
                company = CompanyConfigurations.objects.filter(id=id, is_deleted=False).first()
                if not company:
                    return Response({
                        "message": "Company not found",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_404_NOT_FOUND)

                serializer = CompanyConfigurationsSerializer(company)
                return Response({
                    "message": "Company fetched successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)

            else:
                companies = CompanyConfigurations.objects.filter(tenant=tenant_id, is_deleted=False).order_by('-id')
                paginator = CustomPageNumberPagination()
                paginated_qs = paginator.paginate_queryset(companies, request)
                serializer = CompanyConfigurationsSerializer(paginated_qs, many=True)
                
                return paginator.get_paginated_response(serializer.data)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            # user = request.user.id
            # tenant = request.user.tenant
            data = request.data.copy()
            # data["tenant"] = tenant
            # data["created_by"] = user  
            serializer = CompanyConfigurationsSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Company created successfully",
                    "success": True,
                    "data": {"id": serializer.data.get("id")}
                }, status=status.HTTP_201_CREATED)
            return Response({
                "message": "Validation error",
                "success": False,
                "errors": serializer.errors 
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request, id):
        try:
            company = CompanyConfigurations.objects.filter(id=id, is_deleted=False).first()
            if not company:
                return Response({
                    "message": "Company not found",
                    "success": False
                }, status=status.HTTP_404_NOT_FOUND)
            serializer = CompanyConfigurationsSerializer(company, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Company updated successfully",
                    "success": True,
                    "data": None
                }, status=status.HTTP_200_OK)
            return Response({
                "message": "Validation error",
                "success": False,
                "errors": True
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, id):
        try:
            company = CompanyConfigurations.objects.filter(id=id, is_deleted=False).first()
            if not company:
                return Response({
                    "message": "Company not found",
                    "success": False,
                    "error": True
                }, status=status.HTTP_404_NOT_FOUND)
            company.is_deleted = True
            company.save()
            return Response({
                "message": "Company deleted successfully",
                "success": True,
                "data": None,
                "error": False
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error":None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class WalletConfigurationAPIView(APIView):
    
    def get(self, request, id=None):
        try:
            tenant_id = request.user.tenant
            if id:
                wallet = WalletConfiguration.objects.filter(id=id, is_deleted=False).first()
                if not wallet:
                    return Response({
                        "message": "Wallet not found",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_404_NOT_FOUND)

                serializer = WalletConfigurationsSerializer(wallet)
                return Response({
                    "message": "Wallet fetched successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)

            else:
                wallets = WalletConfiguration.objects.filter(tenant=tenant_id, is_deleted=False).order_by("-id")
                paginator = CustomPageNumberPagination()
                paginated_qs = paginator.paginate_queryset(wallets, request)
                serializer = WalletConfigurationsSerializer(paginated_qs, many=True)
                return paginator.get_paginated_response(serializer.data)

        except Exception as e:
            print(f"Error: {e}")
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

    def post(self, request):
        try:
            user = request.user.id
            tenant = request.user.tenant
            data = request.data.copy()
            data["tenant"] = tenant
            data["created_by"] = user  # Inject created_by
            serializer = WalletConfigurationsSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Wallet created successfully",
                    "success": True,
                    "data": {"id": serializer.data.get("id")}
                }, status=status.HTTP_201_CREATED)
            return Response({
                "message": "Validation error",
                "success": False,
                "errors": None
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

    def put(self, request, id):
        try:
            wallet = WalletConfiguration.objects.filter(id=id, is_deleted=False).first()
            if not wallet:
                return Response({
                    "message": "Wallet not found",
                    "success": False
                }, status=status.HTTP_404_NOT_FOUND)
            serializer = WalletConfigurationsSerializer(wallet, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Wallet updated successfully",
                    "success": True,
                    "data": None
                }, status=status.HTTP_200_OK)
            return Response({
                "message": "Validation error",
                "success": False,
                "errors": True
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            print(e)
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, id):
        try:
            wallet = WalletConfiguration.objects.filter(id=id, is_deleted=False).first()
            if not wallet:
                return Response({
                    "message": "Wallet not found",
                    "success": False,
                    "error": True
                }, status=status.HTTP_404_NOT_FOUND)
            wallet.is_deleted = True
            wallet.save()
            return Response({
                "message": "Wallet deleted successfully",
                "success": True,
                "data": None,
                "error": False
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class InsuranceTypeAPIView(APIView):
    
    def get(self, request, id=None):
        try:
            if id:
                type = InsuranceType.objects.filter(id=id, is_deleted=False).first()
                if not type:
                    return Response({
                        "message": "Type not found",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_404_NOT_FOUND)

                serializer = InsuranceTypeSerializer(type)
                return Response({
                    "message": "Type fetched successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)
            
            else:
                types = InsuranceType.objects.filter(is_deleted=False)
                serializer = InsuranceTypeSerializer(types, many=True)
                return Response({
                    "message": "Type list fetched successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": str(e),
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class InsuranceNameAPIView(APIView):
    def get(self, request):
        try:
            tenant_id = request.user.tenant
            insurances = InsuranceConfiguration.objects.filter(tenant=tenant_id, is_deleted=False)

            if not insurances.exists():
                return Response({
                    "message": "No insurance records found",
                    "success": False,
                    "error": True,
                    "data": []
                }, status=status.HTTP_204_NO_CONTENT)

            data = [
                {
                    "id": insurance.id,
                    "insurance_name": insurance.insurance_name or ""
                }
                for insurance in insurances
            ]

            return Response({
                "message": "Insurance list fetched successfully",
                "success": True,
                "error": False,
                "data": data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "An error occurred while fetching insurances",
                "success": False,
                "error": True,
                "details": str(e),
                "data": []
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class InsurancePlansByInsuranceIDAPIView(APIView):
    def get(self, request, insurance_id):
        try:
            insurance = InsuranceConfiguration.objects.get(id=insurance_id, is_deleted=False)

            plans = InsurancePlans.objects.filter(insurance_configuration=insurance)
            if not plans.exists():
                return Response({
                    "message": "No plans found for this insurance",
                    "success": False,
                    "error": True,
                    "data": []
                }, status=status.HTTP_204_NO_CONTENT)

            serializer = InsurancePlansSerializer(plans, many=True)
            return Response({
                "message": "Plans fetched successfully",
                "success": True,
                "error": False,
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except InsuranceConfiguration.DoesNotExist:
            return Response({
                "message": "Insurance not found",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({
                "message": "An error occurred while fetching plans",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CompanyByInsuranceAPIView(APIView):
    def get(self, request, insurance_id):
        try:
            tenant_id = request.user.tenant
            companies = CompanyConfigurations.objects.filter(
                tenant=tenant_id,
                insurance_configuration_id=insurance_id,
                is_deleted=False
            )

            if not companies.exists():
                return Response({
                    "message": "No company records found for this insurance",
                    "success": False,
                    "error": True,
                    "data": []
                }, status=status.HTTP_204_NO_CONTENT)

            data = [
                {
                    "id": company.id,
                    "company_name": company.company_name or ""
                }
                for company in companies
            ]

            return Response({
                "message": "Company names fetched successfully",
                "success": True,
                "error": False,
                "data": data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "details": str(e),
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PlanPurchaseDetailsAPIView(APIView):
    def get(self, request, id=None):
        try:
            tenant_id = request.user.tenant

            if id:
                purchase_detail = PlanPurchaseDeatils.objects.filter(id=id, is_deleted=False).first()
                if not purchase_detail:
                    return Response({
                        "message": "Plan purchase detail not found",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_404_NOT_FOUND)

                serializer = PlanPurchaseDetailsSerializer(purchase_detail)
                return Response({
                    "message": "Plan purchase detail fetched successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)

            else:
                purchases = PlanPurchaseDeatils.objects.filter(tenant=tenant_id, is_deleted=False).order_by('-id')
                paginator = CustomPageNumberPagination()
                paginated_qs = paginator.paginate_queryset(purchases, request)
                serializer = PlanPurchaseDetailsSerializer(paginated_qs, many=True)
                
                return paginator.get_paginated_response(serializer.data)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    def post(self, request):
        try:
            user = request.user.id
            tenant = request.user.tenant
            data = request.data.copy()
            data["tenant"] = tenant
            data["created_by"] = user  # Inject created_by
            personal_details_data = request.data.get("personal_details", {})

            serializer = PlanPurchaseDetailsSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
            
                personal_details_serializer = PersonalDetailsSerializer(data=personal_details_data)
                if personal_details_serializer.is_valid():
                    personal_details_serializer.save(plan_purchase_details=serializer.instance)
                    return Response({
                        "message": "Plan purchase details and personal details created successfully",
                        "success": True,
                        "error": False
                    }, status=status.HTTP_201_CREATED)
            
            return Response({
                "message": "Validation error",
                "success": False,
                "error": True
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": str(e),
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    def put(self, request, id):
        try:
            purchase_detail = PlanPurchaseDeatils.objects.filter(id=id, is_deleted=False).first()
            if not purchase_detail:
                return Response({
                    "message": "Plan purchase detail not found",
                    "success": False,
                    "error": True
                }, status=status.HTTP_404_NOT_FOUND)

            personal_details_data = request.data.pop('personal_details', {})
            serializer = PlanPurchaseDetailsSerializer(purchase_detail, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()

                # Update personal details
                personal_details = PersonalDetails.objects.filter(plan_purchase_details=purchase_detail).first()
                if personal_details:
                    personal_details_serializer = PersonalDetailsSerializer(personal_details, data=personal_details_data, partial=True)
                    if personal_details_serializer.is_valid():
                        personal_details_serializer.save()
                    else:
                        return Response({
                            "message": "Invalid personal details",
                            "success": False,
                            "error": True
                        }, status=status.HTTP_400_BAD_REQUEST)

                return Response({
                    "message": "Plan purchase details updated successfully",
                    "success": True,
                    "error": False
                }, status=status.HTTP_200_OK)

            return Response({
                "message": "Validation error",
                "success": False,
                "error": True
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": str(e),
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class CustomerConfigurationsAPIView(APIView):

    def get(self, request, id=None):
        try:
            # tenant_id = request.user.tenant
            tenant_id = 1

            if id:
                customer = CustomerConfigurations.objects.filter(id=id, is_deleted=False).first()
                if not customer:
                    return Response({
                        "message": "Customer not found",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_404_NOT_FOUND)

                serializer = CustomerConfigurationsSerializer(customer)
                return Response({
                    "message": "Customer fetched successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)

            else:
                customers = CustomerConfigurations.objects.filter(tenant=tenant_id, is_deleted=False).order_by('-id')
                paginator = CustomPageNumberPagination()
                paginated_qs = paginator.paginate_queryset(customers, request)
                serializer = CustomerConfigurationsSerializer(paginated_qs, many=True)
                
                return paginator.get_paginated_response(serializer.data)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            # user = request.user.id
            # tenant = request.user.tenant
            data = request.data.copy()
            # data["tenant"] = tenant
            # data["created_by"] = user  
            serializer = CustomerConfigurationsSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Customer created successfully",
                    "success": True,
                    "data": {"id": serializer.data.get("id")}
                }, status=status.HTTP_201_CREATED)
            return Response({
                "message": "Validation error",
                "success": False,
                "errors": serializer.errors 
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request, id):
        try:
            customer = CustomerConfigurations.objects.filter(id=id, is_deleted=False).first()
            if not customer:
                return Response({
                    "message": "Customer not found",
                    "success": False
                }, status=status.HTTP_404_NOT_FOUND)
            serializer = CustomerConfigurationsSerializer(customer, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Customer updated successfully",
                    "success": True,
                    "data": {"id": serializer.data.get("id")}
                }, status=status.HTTP_200_OK)
            return Response({
                "message": "Validation error",
                "success": False,
                "errors": True
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, id):
        try:
            customer = CustomerConfigurations.objects.filter(id=id, is_deleted=False).first()
            if not customer:
                return Response({
                    "message": "Customer not found",
                    "success": False,
                    "error": True
                }, status=status.HTTP_404_NOT_FOUND)
            customer.is_deleted = True
            customer.save()
            return Response({
                "message": "Customer deleted successfully",
                "success": True,
                "data": None,
                "error": False
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error":None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PlanConfigurationsAPIView(APIView):

    def get(self, request, id=None):
        try:
            # tenant_id = request.user.tenant
            tenant_id = 1

            if id:
                plan = PlanConfigurations.objects.filter(id=id, is_deleted=False).first()
                if not plan:
                    return Response({
                        "message": "Plan not found",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_404_NOT_FOUND)

                serializer = PlanConfigurationsSerializer(plan)
                return Response({
                    "message": "Plan fetched successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)

            else:
                plans = PlanConfigurations.objects.filter(tenant=tenant_id, is_deleted=False).order_by('-id')
                paginator = CustomPageNumberPagination()
                paginated_qs = paginator.paginate_queryset(plans, request)
                serializer = PlanConfigurationsSerializer(paginated_qs, many=True)
                
                return paginator.get_paginated_response(serializer.data)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            # user = request.user.id
            # tenant = request.user.tenant
            data = request.data.copy()
            # data["tenant"] = tenant
            # data["created_by"] = user  
            serializer = PlanConfigurationsSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "plan created successfully",
                    "success": True,
                    "data": {"id": serializer.data.get("id")}
                }, status=status.HTTP_201_CREATED)
            return Response({
                "message": "Validation error",
                "success": False,
                "errors": serializer.errors 
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request, id):
        try:
            plan = PlanConfigurations.objects.filter(id=id, is_deleted=False).first()
            if not plan:
                return Response({
                    "message": "Plan not found",
                    "success": False
                }, status=status.HTTP_404_NOT_FOUND)
            serializer = PlanConfigurationsSerializer(plan, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Plan updated successfully",
                    "success": True,
                    "data": None
                }, status=status.HTTP_200_OK)
            return Response({
                "message": "Validation error",
                "success": False,
                "errors": True
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, id):
        try:
            plan = PlanConfigurations.objects.filter(id=id, is_deleted=False).first()
            if not plan:
                return Response({
                    "message": "Plan not found",
                    "success": False,
                    "error": True
                }, status=status.HTTP_404_NOT_FOUND)
            plan.is_deleted = True
            plan.save()
            return Response({
                "message": "Plan deleted successfully",
                "success": True,
                "data": None,
                "error": False
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error":None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class WalletConfigurationAPIView(APIView):

    def get(self, request, id=None):
        try:
            # tenant_id = request.user.tenant
            tenant_id = 1

            if id:
                wallet = WalletConfiguration.objects.filter(id=id, is_deleted=False).first()
                if not wallet:
                    return Response({
                        "message": "Wallet not found",
                        "success": False,
                        "error": True,
                        "data": None
                    }, status=status.HTTP_404_NOT_FOUND)

                serializer = WalletConfigurationSerializer(wallet)
                return Response({
                    "message": "Wallet fetched successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)

            else:
                wallets = WalletConfiguration.objects.filter(tenant=tenant_id, is_deleted=False).order_by('-id')
                paginator = CustomPageNumberPagination()
                paginated_qs = paginator.paginate_queryset(wallets, request)
                serializer = WalletConfigurationSerializer(paginated_qs, many=True)
                
                return paginator.get_paginated_response(serializer.data)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "data": None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            # user = request.user.id
            # tenant = request.user.tenant
            data = request.data.copy()
            # data["tenant"] = tenant
            # data["created_by"] = user  
            serializer = WalletConfigurationSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Wallet created successfully",
                    "success": True,
                    "data": {"id": serializer.data.get("id")}
                }, status=status.HTTP_201_CREATED)
            return Response({
                "message": "Validation error",
                "success": False,
                "errors": serializer.errors 
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request, id):
        try:
            wallet = WalletConfiguration.objects.filter(id=id, is_deleted=False).first()
            if not wallet:
                return Response({
                    "message": "Wallet not found",
                    "success": False
                }, status=status.HTTP_404_NOT_FOUND)
            serializer = WalletConfigurationSerializer(wallet, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Wallet updated successfully",
                    "success": True,
                    "data": None
                }, status=status.HTTP_200_OK)
            return Response({
                "message": "Validation error",
                "success": False,
                "errors": True
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, id):
        try:
            wallet = WalletConfiguration.objects.filter(id=id, is_deleted=False).first()
            if not wallet:
                return Response({
                    "message": "Wallet not found",
                    "success": False,
                    "error": True
                }, status=status.HTTP_404_NOT_FOUND)
            wallet.is_deleted = True
            wallet.is_active = False  
            wallet.save()
            return Response({
                "message": "Plan deleted successfully",
                "success": True,
                "data": None,
                "error": False
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error":None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class RechargeWalletAPIView(APIView):
    def post(self, request, customer_id):
        try:
            # Find wallet by customer_id
            wallet = WalletConfiguration.objects.filter(customer_id=customer_id, is_deleted=False).first()
            if not wallet:
                return Response({
                    "message": "Wallet not found for this customer",
                    "success": False,
                    "error": True
                }, status=status.HTTP_404_NOT_FOUND)

            amount = request.data.get("amount")
            reason = request.data.get("reason", "Wallet Recharge")

            if not amount or float(amount) <= 0:
                return Response({
                    "message": "Invalid amount",
                    "success": False,
                    "error": True
                }, status=status.HTTP_400_BAD_REQUEST)

            amount = Decimal(amount)

            # 1. Add wallet balance (Recharge)
            wallet.wallet_amount += amount
            wallet.save()

            # 2. Create WalletDetails entry
            WalletDetails.objects.create(
                wallet=wallet,
                amount=amount,
                transaction_type="CREDIT",   # recharge means credit
                reason=reason,
                # tenant=wallet.tenant,
                # created_by=request.user.id if request.user.is_authenticated else 1
            )

            return Response({
                "message": "Wallet recharged successfully",
                "success": True,
                "data": {"new_balance": wallet.wallet_amount}
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
def export_transactions_to_csv(transactions):
    # Convert queryset to DataFrame
    data = [
        {
            "Transaction ID": t.transaction_id,
            "Amount": t.amount,
            "Type": t.transaction_type,
            "Date": t.transaction_date,
            "Time": t.transaction_time,
            "Reason": t.reason,
        }
        for t in transactions
    ]
    df = pd.DataFrame(data)

    response = HttpResponse(content_type="text/csv")
    response['Content-Disposition'] = 'attachment; filename="wallet_transactions.csv"'
    df.to_csv(path_or_buf=response, index=False)
    return response


def export_transactions_to_pdf(transactions):
    response = HttpResponse(content_type="application/pdf")
    response['Content-Disposition'] = 'attachment; filename="wallet_transactions.pdf"'

    p = canvas.Canvas(response, pagesize=A4)
    width, height = A4
    y = height - 50

    p.setFont("Helvetica-Bold", 14)
    p.drawString(200, y, "Wallet Transaction History")
    y -= 40

    p.setFont("Helvetica", 10)
    for txn in transactions:
        line = f"{txn.transaction_id} | {txn.transaction_type} | {txn.amount} | {txn.transaction_date} {txn.transaction_time} | {txn.reason}"
        p.drawString(50, y, line)
        y -= 20
        if y < 50:  # Add new page
            p.showPage()
            y = height - 50
            p.setFont("Helvetica", 10)

    p.save()
    return response


class WalletTransactionExportAPIView(APIView):
    def post(self, request, customer_id):
        try:
            wallet = WalletConfiguration.objects.filter(
                customer_id=customer_id, is_deleted=False
            ).first()
            if not wallet:
                return Response({
                    "message": "Wallet not found",
                    "success": False,
                    "error": True
                }, status=status.HTTP_404_NOT_FOUND)

            # 2. Get filters from request body
            start_date = request.data.get("start_date")
            end_date = request.data.get("end_date")
            export_type = request.data.get("export", "csv").lower() 

            # 3. Filter transactions
            transactions = WalletDetails.objects.filter(
                wallet=wallet, is_deleted=False
            ).order_by('-transaction_date')

            if start_date and end_date:
                transactions = transactions.filter(
                    transaction_date__range=[start_date, end_date]
                )

            # 4. Export
            if export_type == "pdf":
                return export_transactions_to_pdf(transactions)
            else:
                return export_transactions_to_csv(transactions)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GroupHealthDetailsAPIView(APIView):

    def post(self, request):
        try:
            raw_data = request.data.copy()

            # Extract IDs
            customer_id = raw_data.get("customer")
            company_id = raw_data.get("company")
            plan_id = raw_data.get("plan")
            family_choice = raw_data.get("family_combination")

            # Fix family_choice if list
            if isinstance(family_choice, list) and len(family_choice) > 0:
                family_choice = family_choice[0]

            # --- Validate required fields ---
            if not (customer_id and company_id and plan_id and family_choice):
                return Response({
                    "message": "Missing required fields: customer, company, plan, family_combination",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_400_BAD_REQUEST)

            # --- Fetch objects ---
            try:
                customer = CustomerConfigurations.objects.get(id=customer_id, is_deleted=False)
            except CustomerConfigurations.DoesNotExist:
                return Response({
                    "message": "Customer not found",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

            try:
                company = CompanyConfigurations.objects.get(id=company_id, is_deleted=False)
            except CompanyConfigurations.DoesNotExist:
                return Response({
                    "message": "Company not found",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

            try:
                plan = PlanConfigurations.objects.get(id=plan_id, is_deleted=False)
            except PlanConfigurations.DoesNotExist:
                return Response({
                    "message": "Plan not found",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

            # --- Find Premium ---
            premium = None
            for option in plan.family_combination:
                if option.get("family_definition", "").strip().lower() == family_choice.strip().lower():
                    premium = Decimal(option.get("total", "0"))
                    break

            if not premium:
                return Response({
                    "message": f"Invalid family combination for this plan ({family_choice})",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_400_BAD_REQUEST)

            # --- Wallet Validation ---
            wallet = WalletConfiguration.objects.filter(customer=customer, is_deleted=False).first()
            if not wallet:
                return Response({
                    "message": "Wallet not found for this customer",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

            if wallet.wallet_amount < premium:
                return Response({
                    "message": "Insufficient wallet balance",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_400_BAD_REQUEST)

            # --- Deduct Wallet ---
            wallet.wallet_amount -= premium
            wallet.save()

            WalletDetails.objects.create(
                wallet=wallet,
                amount=premium,
                transaction_type="DEBIT",
                reason=f"Child Policy Purchase ({family_choice})"
            )

            # --- Certification No ---
            last_count = GroupHealthDetails.objects.filter(customer=customer).count() + 1
            certification_number = f"{customer.master_policy_number}/{last_count:07d}"

            # --- Build data for serializer ---
            clean_data = {
                "customer": int(customer_id),
                "company": int(company_id),
                "plan": int(plan_id),
                "certificaton_no": certification_number,
                "employee_id": raw_data.get("employee_id"),
                "emi_amount": raw_data.get("emi_amount") or 0,
                "start_date": raw_data.get("start_date"),
                "end_date": raw_data.get("end_date"),
                "family_combination": family_choice,
            }

            if raw_data.get("personal_details"):
                clean_data["personal_details"] = json.loads(raw_data.get("personal_details"))
            if raw_data.get("nominee_details"):
                clean_data["nominee_details"] = json.loads(raw_data.get("nominee_details"))

            serializer = GroupHealthDetailsSerializer(data=clean_data)
            if serializer.is_valid():
                group_health = serializer.save()
                return Response({
                    "message": "Child policy created successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_201_CREATED)

            return Response({
                "message": "Validation failed",
                "success": False,
                "error": True,
                "data": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "message": "Unexpected server error",
                "success": False,
                "error": True,
                "data": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get(self, request, id=None):
        tenant_id = 1  
        if id:
            try:
                group_health = GroupHealthDetails.objects.get(id=id, is_deleted=False)
                serializer = GroupHealthDetailsSerializer(group_health)
                return Response({
                    "message": "Group Health Insurance Child policy fetched successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)

            except GroupHealthDetails.DoesNotExist:
                return Response({
                    "message": "Group Health Insurance Child policy not found",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

        else:
            group_healths = GroupHealthDetails.objects.filter(is_deleted=False).order_by("-id")

            paginator = CustomPageNumberPagination()
            paginated_qs = paginator.paginate_queryset(group_healths, request)
            serializer = GroupHealthDetailsSerializer(paginated_qs, many=True)

            return paginator.get_paginated_response({
                "message": "Group Health Insurance Child policies fetched successfully",
                "success": True,
                "error": False,
                "data": serializer.data
            })
    
class BulkGroupHealthUploadAPIView(APIView):

    def post(self, request):
        try:
            payload = request.data
            if not isinstance(payload, list):
                return Response(
                    {
                        "success": False,
                        "error": True,
                        "message": "Invalid data format. Expected a list of objects.",
                        "results": []
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            results = []
            success_count = 0
            fail_count = 0

            for index, item in enumerate(payload, start=1):
                try:
                    company_name = item.get("company_name", "").strip()
                    customer_name = item.get("customer_name", "").strip()
                    plan_name = item.get("plan_name", "").strip()
                    family_choice = item.get("family_combination")

                    if not (company_name and customer_name and plan_name):
                        results.append({
                            "index": index,
                            "status": "failed",
                            "error": "Missing company_name / customer_name / plan_name"
                        })
                        fail_count += 1
                        continue

                    company = CompanyConfigurations.objects.filter(
                        company_name__iexact=company_name, is_deleted=False
                    ).first() or CompanyConfigurations.objects.filter(
                        company_name__icontains=company_name, is_deleted=False
                    ).first()

                    customer = CustomerConfigurations.objects.filter(
                        customer_name__iexact=customer_name, is_deleted=False
                    ).first() or CustomerConfigurations.objects.filter(
                        customer_name__icontains=customer_name, is_deleted=False
                    ).first()

                    plan = PlanConfigurations.objects.filter(
                        plan_name__iexact=plan_name, is_deleted=False
                    ).first() or PlanConfigurations.objects.filter(
                        plan_name__icontains=plan_name, is_deleted=False
                    ).first()

                    if not company or not customer or not plan:
                        results.append({
                            "index": index,
                            "status": "failed",
                            "error": "Company/Customer/Plan not found"
                        })
                        fail_count += 1
                        continue

                    premium = None
                    for option in plan.family_combination:
                        if option.get("family_definition") == family_choice:
                            premium = Decimal(option.get("total", "0"))
                            break

                    if not premium:
                        results.append({
                            "index": index,
                            "status": "failed",
                            "error": f"Invalid family combination: {family_choice}"
                        })
                        fail_count += 1
                        continue

                    wallet = WalletConfiguration.objects.filter(customer=customer, is_deleted=False).first()
                    if not wallet:
                        results.append({
                            "index": index,
                            "status": "failed",
                            "error": "Wallet not found for this customer"
                        })
                        fail_count += 1
                        continue

                    if wallet.wallet_amount < premium:
                        results.append({
                            "index": index,
                            "status": "failed",
                            "error": "Insufficient wallet balance"
                        })
                        fail_count += 1
                        continue

                    wallet.wallet_amount -= premium
                    wallet.save()

                    WalletDetails.objects.create(
                        wallet=wallet,
                        amount=premium,
                        transaction_type="DEBIT",
                        reason=f"Child Policy Purchase ({family_choice})"
                    )

                    master_policy_no = customer.master_policy_number
                    existing_count = GroupHealthDetails.objects.filter(customer=customer).count() + 1
                    certification_number = f"{master_policy_no}/{str(existing_count).zfill(7)}"


                    group_health_data = {
                        "customer": customer.id,
                        "company": company.id,
                        "plan": plan.id,
                        "certification_number": certification_number,
                        "employee_id": item.get("employee_id"),
                        "emi_amount": item.get("emi_amount", None),
                        "start_date": item.get("start_date"),
                        "end_date": item.get("end_date"),
                        "family_combination": family_choice,
                    }

                    serializer = GroupHealthDetailsSerializer(data=group_health_data)
                    if serializer.is_valid():
                        group_health = serializer.save()

                        # Save personal details
                        for pd in item.get("personal_details", []):
                            PersonalDetails.objects.create(
                                group_health=group_health,
                                insured_name=pd.get("insured_name"),
                                date_of_birth=pd.get("date_of_birth"),
                                age=pd.get("age"),
                                gender=pd.get("gender"),
                                relationship=pd.get("relationship"),
                                address=pd.get("address"),
                                contact_number=pd.get("contact_number"),
                                email=pd.get("email")
                            )

                        for nd in item.get("nominee_details", []):
                            NomineeDetails.objects.create(
                                group_health=group_health,
                                nominee_name=nd.get("nominee_name"),
                                date_of_birth=nd.get("date_of_birth"),
                                relationship=nd.get("relationship"),
                            )

                        results.append({
                            "index": index,
                            "status": "success",
                            "certification_number": certification_number
                        })
                        success_count += 1
                    else:
                        results.append({
                            "index": index,
                            "status": "failed",
                            "error": serializer.errors
                        })
                        fail_count += 1

                except Exception as e:
                    results.append({
                        "index": index,
                        "status": "failed",
                        "error": str(e)
                    })
                    fail_count += 1

            if success_count and not fail_count:
                return Response(
                    {
                        "success": True,
                        "error": False,
                        "message": "Bulk upload completed successfully",
                        "results": results,
                    },
                    status=status.HTTP_200_OK
                )
            elif fail_count and not success_count:
                return Response(
                    {
                        "success": False,
                        "error": True,
                        "message": "Bulk upload failed. No records processed.",
                        "results": results,
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            else:
                return Response(
                    {
                        "success": True,
                        "error": True,
                        "message": "Bulk upload partially completed",
                        "results": results,
                    },
                    status=status.HTTP_207_MULTI_STATUS
                )

        except Exception as e:
            return Response(
                {
                    "success": False,
                    "error": True,
                    "message": "Unexpected server error",
                    "details": str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
class RelationshipDetailsAPIView(APIView):

    def get(self, request, pk=None):
        try:
            if pk:
                relationship = get_object_or_404(RelationshipDetails,pk=pk, is_deleted=False)
                serializer = RelationshipDetailsSerializer(relationship)
            else:
                relationship = RelationshipDetails.objects.filter(is_deleted=False).order_by("-id")
                serializer = RelationshipDetailsSerializer(relationship, many=True)

            return Response({
                "message": "Relationship Deatils fetched successfully",
                "success": True,
                "error": False,
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            serializer = RelationshipDetailsSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Relationship created successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_201_CREATED)
            return Response({
                "message": "Validation failed",
                "success": False,
                "error": True,
                "data": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request, pk):
        try:
            relationship = RelationshipDetails.objects.filter(pk=pk, is_deleted=False).first()
            if not relationship:
                return Response({
                    "message": "Relationship not found",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

            serializer = RelationshipDetailsSerializer(relationship, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Relationship updated successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)
            return Response({
                "message": "Validation failed",
                "success": False,
                "error": True,
                "data": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, id):
        try:
            relationship = RelationshipDetails.objects.filter(id=id, is_deleted=False).first()
            if not relationship:
                return Response({
                    "message": "Relationship not found",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

            relationship.is_deleted = True
            relationship.save()
            return Response({
                "message": "Relationship deleted successfully",
                "success": True,
                "error": False
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class FamilyCombinationDetailsAPIView(APIView):

    def get(self, request, pk=None):
        try:
            if pk:
                family = get_object_or_404(FamilyCombinationDetails, pk=pk, is_deleted=False)
                serializer = FamilyCombinationDetailsSerializer(family)

            else:
                family = FamilyCombinationDetails.objects.filter(is_deleted=False).order_by("-id")
                serializer = FamilyCombinationDetailsSerializer(family, many=True)

            return Response({
                "message": "Family Combinations fetched successfully",
                "success": True,
                "error": False,
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            serializer = FamilyCombinationDetailsSerializer(data=request.data)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Family Combination created successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_201_CREATED)
            return Response({
                "message": "Validation failed",
                "success": False,
                "error": True,
                "data": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request, pk):
        try:
            family = FamilyCombinationDetails.objects.filter(pk=pk, is_deleted=False).first()
            if not family:
                return Response({
                    "message": "Family Combination not found",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

            serializer = FamilyCombinationDetailsSerializer(family, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response({
                    "message": "Family Combination updated successfully",
                    "success": True,
                    "error": False,
                    "data": serializer.data
                }, status=status.HTTP_200_OK)
            return Response({
                "message": "Validation failed",
                "success": False,
                "error": True,
                "data": serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, id):
        try:
            family = FamilyCombinationDetails.objects.filter(id=id, is_deleted=False).first()
            if not family:
                return Response({
                    "message": "Family Combination not found",
                    "success": False,
                    "error": True,
                    "data": None
                }, status=status.HTTP_404_NOT_FOUND)

            family.is_deleted = True
            family.save()
            return Response({
                "message": "Family Combination deleted successfully",
                "success": True,
                "error": False
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class InsuranceCompanyDropdown(APIView):
    def get(self, request, *args, **kwargs):
        try:
            company = CompanyConfigurations.objects.filter(is_deleted=False).order_by("-id")
            serializer = CompanyConfigurationsSerializer(company, many=True)

            return Response({
                "message": "Insurance Company fetched successfully",
                "success": True,
                "error": False,
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class CustomerDropdown(APIView):
    def get(self, request, *args, **kwargs):
        try:
            customer = CustomerConfigurations.objects.filter(is_deleted=False).order_by("-id")
            serializer = CustomerConfigurationsSerializer(customer, many=True)

            return Response({
                "message": "Customer Details fetched successfully",
                "success": True,
                "error": False,
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class PlanDropdown(APIView):
    def get(self, request, *args, **kwargs):
        try:
            plan = PlanConfigurations.objects.filter(is_deleted=False).order_by("-id")
            serializer = PlanConfigurationsSerializer(plan, many=True)

            return Response({
                "message": "Plan Details fetched successfully",
                "success": True,
                "error": False,
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class TransactionHistory(APIView):
    def get(self, request, customer_id=None):
        try:
            if customer_id:
                trans = WalletDetails.objects.filter(
                    is_deleted=False, 
                    customer_id=customer_id
                ).order_by("-id")
                message = f"Transaction details fetched successfully for customer {customer_id}"
            else:
                trans = WalletDetails.objects.filter(is_deleted=False).order_by("-id")
                message = "All transaction details fetched successfully"

            serializer = WalletDetailsSerializer(trans, many=True)

            return Response({
                "message": message,
                "success": True,
                "error": False,
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                "message": "Unexpected error occurred",
                "success": False,
                "error": True,
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
