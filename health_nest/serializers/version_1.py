from rest_framework import serializers
from health_nest.models import (CustomerConfigurations,InsuranceConfiguration,InsurancePlans,InsurancePlanDetails,FamilyConfigurations,CompanyConfigurations,GroupHealthDetails,
                                WalletConfiguration,InsuranceType, PlanPurchaseDeatils, PersonalDetails,PlanConfigurations,WalletDetails,NomineeDetails,RelationshipDetails,FamilyCombinationDetails)

import qrcode
import base64
from io import BytesIO

class CompanyConfigurationsSerializer(serializers.ModelSerializer):

    class Meta:
        model = CompanyConfigurations
        fields = '__all__'
        
class CustomerConfigurationsSerializer(serializers.ModelSerializer):

    class Meta:
        model = CustomerConfigurations
        fields = '__all__'

class FamilyCombinationSerializer(serializers.Serializer):
    family_definition = serializers.CharField()
    net_amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    gst = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    total = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)


class PlanConfigurationsSerializer(serializers.ModelSerializer):
    insurance_company_name = serializers.CharField(
        source="insurance_company.company_name",
        read_only=True
    )

    class Meta:
        model = PlanConfigurations
        fields = "__all__"



class WalletDetailsSerializer(serializers.ModelSerializer):

    customer_name = serializers.CharField(source='customer.customer_name', read_only=True)
    balance_amount = serializers.DecimalField(source='wallet.wallet_amount',max_digits=12,decimal_places=2, read_only=True)
    class Meta:
        model = WalletDetails
        fields = '__all__'

class WalletConfigurationSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.customer_name', read_only=True)
    wallet_details = WalletDetailsSerializer(many=True, read_only=True)

    class Meta:
        model = WalletConfiguration
        fields = '__all__'

class PersonalDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PersonalDetails
        exclude = ('group_health',)

class NomineeDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = NomineeDetails
        exclude = ('group_health',)

class GroupHealthDetailsSerializer(serializers.ModelSerializer):
    # Foreign Keys
    customer = serializers.PrimaryKeyRelatedField(
        queryset=CustomerConfigurations.objects.all(), write_only=True
    )
    company = serializers.PrimaryKeyRelatedField(
        queryset=CompanyConfigurations.objects.all(), write_only=True
    )
    plan = serializers.PrimaryKeyRelatedField(
        queryset=PlanConfigurations.objects.all(), write_only=True
    )

    # Nested serializers (read-only)
    customer_details = CustomerConfigurationsSerializer(source="customer", read_only=True)
    company_details = CompanyConfigurationsSerializer(source="company", read_only=True)
    plan_details = PlanConfigurationsSerializer(source="plan", read_only=True)

    personal_details = PersonalDetailsSerializer(many=True, read_only=True)
    nominee_details = NomineeDetailsSerializer(many=True, read_only=True)

    qr_code = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = GroupHealthDetails
        fields = "__all__"
        extra_kwargs = {
            "certification_number": {"read_only": True}
        }

    def create(self, validated_data):
        customer = validated_data.get("customer")
        if not customer or not customer.master_policy_number:
            raise serializers.ValidationError("Customer must have a master policy number")

        # Find last record for this customer to increment certificate number
        last_record = GroupHealthDetails.objects.filter(customer=customer).order_by("id").last()
        if last_record and last_record.certification_number:
            try:
                last_seq = int(last_record.certification_number.split("/")[-1])
            except ValueError:
                last_seq = 0
        else:
            last_seq = 0

        new_seq = str(last_seq + 1).zfill(7)
        new_cert_number = f"{customer.master_policy_number}/{new_seq}"

        validated_data["certification_number"] = new_cert_number
        return super().create(validated_data)

    def get_qr_code(self, obj):
        qr_text = (
            f"Insurance Company: {obj.company.company_name}\n"
            f"Policy No: {obj.certification_number}\n"
            f"Customer: {obj.customer.customer_name}\n"
            f"Plan: {obj.plan.plan_name}\n"
            f"Policy Period: {obj.start_date} to {obj.end_date}\n\n"
        )

        # Add insured persons
        insured_list = obj.personal_details.all()
        if insured_list.exists():
            qr_text += "Insured Persons:\n"
            for insured in insured_list:
                qr_text += f" - {insured.insured_name} ({insured.relationship})\n"
        else:
            qr_text += "Insured Persons: N/A\n"

        # Add nominees
        nominee_list = obj.nominee_details.all()
        if nominee_list.exists():
            qr_text += "\nNominees:\n"
            for nominee in nominee_list:
                qr_text += f" - {nominee.nominee_name} ({nominee.relationship})\n"
        else:
            qr_text += "\nNominees: N/A\n"

        # Generate QR Code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4,
        )
        qr.add_data(qr_text)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        img_str = base64.b64encode(buffer.getvalue()).decode("utf-8")

        return f"data:image/png;base64,{img_str}"



class RelationshipDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = RelationshipDetails
        fields = "__all__"


class FamilyCombinationDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = FamilyCombinationDetails
        fields = "__all__"




class InsuranceTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = InsuranceType
        fields = ['id', 'insurance_type']

class InsurancePlansSerializer(serializers.ModelSerializer):
    class Meta:
        model = InsurancePlans
        fields = ['id', 'plan_name', 'insurance_configuration']

class InsuranceConfigurationSerializer(serializers.ModelSerializer):
    insurance_type = serializers.CharField(source='insurance_type.insurance_type',read_only=True)
    insurance_type_id = serializers.CharField(source='insurance_type.id',read_only=True)
    class Meta:
        model = InsuranceConfiguration
        fields = '__all__'

class FamilyConfigurationsSerializer(serializers.ModelSerializer):
    class Meta:
        model = FamilyConfigurations
        fields = '__all__'


class InsurancePlanDetailsSerializer(serializers.ModelSerializer):
    insurance_name = serializers.CharField(source='insurance_configuration.insurance_name',read_only=True)
    plan_name = serializers.CharField(source='insurance_plan.plan_name',read_only=True)
    family_configurations = FamilyConfigurationsSerializer(many=True, read_only=True)
    class Meta:
        model = InsurancePlanDetails
        fields = '__all__'

    

class WalletConfigurationsSerializer(serializers.ModelSerializer):
    insurance_name = serializers.CharField(source='company_name.insurance_configuration.insurance_name', read_only=True)
    company = serializers.CharField(source='company_name.company_name', read_only=True)
    class Meta:
        model = WalletConfiguration
        fields = '__all__'

class PlanPurchaseDetailsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlanPurchaseDeatils
        fields = '__all__'
