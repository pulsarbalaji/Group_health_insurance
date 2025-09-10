from django.db import models
from django.core.validators import RegexValidator
from django.core.validators import MinValueValidator
from django.utils import timezone



class CompanyConfigurations(models.Model):

    tenant = models.IntegerField(blank=True, null=True,default=1)        
    # Company Details
    company_name = models.CharField(max_length=255, blank=True, null=True)
    company_logo = models.ImageField(upload_to='company_logos/', blank=True, null=True)
    contact_person_name = models.CharField(max_length=100, blank=True, null=True)
    contact_number = models.CharField(max_length=12,blank=True,null=True,validators=[RegexValidator(regex=r'^[0-9+\-\s()]{6,20}$',message="Enter a valid phone number.")])

    email = models.EmailField(blank=True,null=True)
    address = models.CharField(max_length=400, blank=True, null=True)
    remarks = models.CharField(max_length=450,blank=True, null=True)

    is_active = models.BooleanField(default=True)
    # Deleted
    is_deleted = models.BooleanField(default=False)

    created_by = models.IntegerField(blank=True, null=True,default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

class CustomerConfigurations(models.Model):
    tenant = models.IntegerField(blank=True, null=True,default=1) 

    customer_name = models.CharField(max_length=255, blank=False, null=False)
    address = models.CharField(max_length=400, blank=True, null=True)
    contact_number = models.CharField(max_length=12,blank=True,null=True,validators=[RegexValidator(regex=r'^[0-9+\-\s()]{6,20}$',message="Enter a valid phone number.")])
    email = models.EmailField(blank=True,null=True)
    master_policy_number = models.CharField(max_length=255, blank=True, null=False)
    master_policy_document = models.FileField(upload_to='Master_ploicy_documents/', blank=True, null=False)

    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)

    created_by = models.IntegerField(blank=True, null=True,default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

class PlanConfigurations(models.Model):
    tenant = models.IntegerField(blank=True, null=True, default=1)

    plan_name = models.CharField(max_length=25, blank=False, null=False)
    plan_code = models.CharField(max_length=25, blank=True, null=True)
    insurance_company = models.ForeignKey(
        CompanyConfigurations,
        on_delete=models.CASCADE,
        related_name='insurance_plan'
)
    start_date = models.DateField(blank=True, null=True)

    family_combination = models.JSONField(blank=True,null=True)

    # net_premium_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=False, null=False)
    # gst = models.DecimalField(max_digits=5, decimal_places=2, blank=False, null=False)
    # total_premium_amount = models.DecimalField(max_digits=12, decimal_places=2, blank=False, null=False)

    coverage_details = models.CharField(max_length=2000, blank=True, null=True)
    plan_document = models.FileField(upload_to='Plan_documents/', blank=True, null=True)

    minimum_purchase_amount = models.IntegerField(blank=True, null=True)
    maximum_persons_covered_per_policy = models.IntegerField(blank=True, null=True)
    coverage_days_in_year = models.IntegerField(blank=False, null=False)

    wellness_benefit = models.CharField(max_length=20, blank=True, null=True)
    hospital_daily_cash_benefit = models.IntegerField(blank=False, null=False)
    personal_accident_benefit = models.IntegerField(blank=False, null=False)
    hospital_cash_limit = models.IntegerField(blank=False, null=False)
    hospital_cash_total_sum_insured_per_family_in_year = models.IntegerField(blank=False, null=False)

    is_active = models.BooleanField(default=True)
    is_deleted = models.BooleanField(default=False)

    created_by = models.IntegerField(blank=True, null=True, default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

class WalletConfiguration(models.Model):

    tenant = models.IntegerField(blank=True, null=True, default=1)

    # Wallet Details
    customer  = models.ForeignKey(CustomerConfigurations,on_delete=models.CASCADE, related_name='wallets',null=True,blank=True)
    wallet_amount = models.DecimalField(max_digits=12,decimal_places=2,validators=[MinValueValidator(0)],default=0.00)

    is_active = models.BooleanField(default=True)
    # Deleted
    is_deleted = models.BooleanField(default=False)
    created_by = models.IntegerField(blank=True, null=True, default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

class WalletDetails(models.Model):
    tenant = models.IntegerField(blank=True, null=True, default=1)

    wallet = models.ForeignKey('WalletConfiguration',on_delete=models.CASCADE,related_name='wallet_details',null=True,blank=True)
    transaction_id = models.CharField(max_length=20, unique=True, editable=False)
    amount = models.DecimalField(max_digits=12, decimal_places=2,validators=[MinValueValidator(0)], default=0.00)
    TRANSACTION_CHOICES = [('CREDIT', 'Credit'),('DEBIT', 'Debit'),]
    transaction_type = models.CharField(max_length=10, choices=TRANSACTION_CHOICES)
    transaction_date = models.DateField(default=timezone.now)   # Current Date
    transaction_time = models.TimeField(default=timezone.now)   # Current Time
    reason = models.CharField(max_length=255, blank=True, null=True)

    is_deleted = models.BooleanField(default=False)
    created_by = models.IntegerField(blank=True, null=True, default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        # Auto-generate transaction_id only for new records
        if not self.transaction_id:
            last_txn = WalletDetails.objects.all().order_by('id').last()
            if last_txn and last_txn.transaction_id.startswith("INS-"):
                last_number = int(last_txn.transaction_id.split("-")[1])
                new_number = last_number + 1
            else:
                new_number = 1
            self.transaction_id = f"INS-{new_number:03d}"  # e.g., INS-001, INS-002

        super().save(*args, **kwargs)

class GroupHealthDetails(models.Model):
    tenant = models.IntegerField(blank=True, null=True,default=1)

    customer = models.ForeignKey('CustomerConfigurations',on_delete=models.CASCADE,related_name='customer_details',null=True,blank=True)
    company = models.ForeignKey('CompanyConfigurations',on_delete=models.CASCADE,related_name='company_details',null=True,blank=True)
    plan = models.ForeignKey('PlanConfigurations',on_delete=models.CASCADE,related_name='wallet_details',null=True,blank=True)
    certification_number = models.CharField(max_length=100, blank=False, null=False, unique=True)
    family_combination = models.CharField(max_length=255, blank=True, null=True)
    employee_id = models.CharField(blank=False, null=False)
    emi_amount = models.DecimalField(blank=True,null=True,max_digits=12, decimal_places=2)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)

    is_deleted = models.BooleanField(default=False)
    created_by = models.IntegerField(blank=True, null=True,default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.certification_number:
            master_policy_number = self.customer.master_policy_number

            # Count existing certifications for this master policy
            existing_count = CustomerConfigurations.objects.filter(
                customer__master_policy_number=master_policy_number
            ).count()

            # Generate sequence (increment count by 1)
            sequence = str(existing_count + 1).zfill(7)  # 0000001, 0000002, etc.

            self.certification_number = f"{master_policy_number}/{sequence}"

        super().save(*args, **kwargs)

class PersonalDetails(models.Model):
    tenant = models.IntegerField(blank=True, null=True)

    group_health = models.ForeignKey('GroupHealthDetails',on_delete=models.CASCADE,related_name='personal_details',null=True,blank=True)
    insured_name= models.CharField(max_length=255, blank=True, null=True)
    date_of_birth= models.DateField(blank=True, null=True)
    age = models.IntegerField(blank=True,null=True)
    gender= models.CharField(max_length=10, blank=True, null=True)
    relationship= models.CharField(max_length=50, blank=True, null=True)
    address = models.CharField(max_length=400, blank=True, null=True)
    contact_number = models.CharField(max_length=12,blank=True,null=True,validators=[RegexValidator(regex=r'^[0-9+\-\s()]{6,20}$',message="Enter a valid phone number.")])
    email = models.EmailField(blank=True,null=True)

    is_deleted = models.BooleanField(default=False)
    created_by = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

class NomineeDetails(models.Model):
    tenant = models.IntegerField(blank=True, null=True)

    group_health = models.ForeignKey('GroupHealthDetails',on_delete=models.CASCADE,related_name='nominee_details',null=True,blank=True)
    nominee_name= models.CharField(max_length=255, blank=True, null=True)
    date_of_birth= models.DateField(blank=True, null=True)
    relationship= models.CharField(max_length=50, blank=True, null=True)
    is_deleted = models.BooleanField(default=False)
    created_by = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

class RelationshipDetails(models.Model):
    tenant = models.IntegerField(blank=True, null=True,default=1)

    relation_ship = models.CharField(max_length=50, blank=False, null=False)

    is_deleted = models.BooleanField(default=False)
    created_by = models.IntegerField(blank=True, null=True,default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

class FamilyCombinationDetails(models.Model):
    tenant = models.IntegerField(blank=True, null=True,default=1)

    family_combination = models.CharField(max_length=50, blank=False, null=False)

    is_deleted = models.BooleanField(default=False)
    created_by = models.IntegerField(blank=True, null=True,default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']






class InsuranceType(models.Model):
    tenant = models.IntegerField(blank=True, null=True)
    insurance_type = models.CharField(max_length=255, blank=True, null=True)

    # Deleted
    is_deleted = models.BooleanField(default=False)
    created_by = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']


class InsuranceConfiguration(models.Model):

    tenant = models.IntegerField(blank=True, null=True)
 
    # Insurance Details
    insurance_name = models.CharField(max_length=255, blank=True, null=True)
    insurance_type = models.ForeignKey(InsuranceType, on_delete=models.CASCADE, null=True, blank=True)
    insurance_logo = models.ImageField(upload_to='insurance_logos/', blank=True, null=True)
    policy_number = models.CharField(max_length=255, blank=True, null=True)
    policy_file = models.FileField(upload_to='policy_files/', blank=True, null=True)
    validate_from = models.DateField(blank=True, null=True)
    validate_to = models.DateField(blank=True, null=True)

    is_active = models.BooleanField(default=True)
    # Deleted
    is_deleted = models.BooleanField(default=False)

    created_by = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.insurance_name


class InsurancePlans(models.Model):

    insurance_configuration = models.ForeignKey(InsuranceConfiguration, on_delete=models.CASCADE, related_name='insurance_plans')
    # Plan Name
    plan_name = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.plan_name

class InsurancePlanDetails(models.Model):

    tenant = models.IntegerField(blank=True, null=True)
    insurance_configuration = models.ForeignKey(InsuranceConfiguration, on_delete=models.CASCADE, related_name='plan_details')
    insurance_plan = models.ForeignKey(InsurancePlans, on_delete=models.CASCADE, related_name='plan_details')
    annual_coverage_days = models.CharField(max_length=255, blank=True, null=True)
    daily_cash_benefit = models.CharField(max_length=255, blank=True, null=True)
    accident_cover = models.CharField(max_length=255, blank=True, null=True)
    hospital_cash_limit = models.CharField(max_length=255, blank=True, null=True)
    wellness_benefit = models.CharField(max_length=255, blank=True, null=True)

    is_active = models.BooleanField(default=True)
    # Deleted
    is_deleted = models.BooleanField(default=False)

    created_by = models.IntegerField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

class FamilyConfigurations(models.Model):

    insurance_plan_details = models.ForeignKey(InsurancePlanDetails, on_delete=models.CASCADE, related_name='family_configurations')
    family_definition = models.CharField(max_length=255, blank=True, null=True)
    premium_amount = models.CharField(max_length=255, blank=True, null=True)
    gst = models.CharField(max_length=255, blank=True, null=True)
    total_amount = models.CharField(max_length=255, blank=True, null=True)





class PlanPurchaseDeatils(models.Model):
    start_date= models.DateField(blank=True, null= True)
    no_of_persons= models.IntegerField(blank=True, null= True)
    employee_id= models.CharField(blank=True, null= True)
    emi_amount= models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)

    address_line_1= models.CharField(max_length=255, blank=True, null=True)
    address_line_2= models.CharField(max_length=255, blank=True, null=True)
    email= models.EmailField(blank=True, null=True)
    phone_number= models.CharField(max_length=15, blank=True, null=True)

    nominee_name= models.CharField(max_length=255, blank=True, null=True)
    nominee_relationship= models.CharField(max_length=255, blank=True, null=True)
    nominee_date_of_birth= models.DateField(blank=True, null=True)

    # Track record of creation and last update
    created_at= models.DateTimeField(auto_now_add=True)
    last_update= models.DateTimeField(auto_now=True)

    tenant= models.IntegerField(default=1, blank=True, null=True)

