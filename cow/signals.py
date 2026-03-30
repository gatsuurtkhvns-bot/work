# models.py дотор HealthRecord-ийн save() методыг override хийх
def save(self, *args, **kwargs):
    super().save(*args, **kwargs) # Эхлээд тэмдэглэлээ хадгална
    
    cow = self.cattle
    if self.status in ['sick', 'treating', 'quarantine']:
        cow.state = 'хэвийн биш'
    elif self.status == 'recovered':
        # Зөвхөн өөр идэвхтэй өвчлөл байхгүй бол 'хэвийн' болгоно
        active_records = HealthRecord.objects.filter(
            cattle=cow, 
            status__in=['sick', 'treating', 'quarantine']
        ).exclude(id=self.id)
        
        if not active_records.exists():
            cow.state = 'хэвийн'
            
    cow.save()