<script src="https://cdn.tailwindcss.com"></script>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
<style>
/* Sidebar болон form input-уудын дотоод зай */
.lg\:w-1\/3 input:not([type="checkbox"]):not([type="radio"]):not([type="hidden"]),
.lg\:w-1\/3 select,
.lg\:w-1\/3 textarea {
    padding: 8px 12px !important;
    line-height: 1.5;
}
</style>
{% extends 'base.html' %}{% load widget_tweaks %}
{% block breadcrumb %}
    <li aria-current="page">
        <div class="flex items-center">
            <svg class="w-4 h-4 text-gray-400 block" fill="currentColor" viewBox="0 0 20 20" xmlns="http://www.w3.org/2000/svg">
                <path fill-rule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clip-rule="evenodd"></path>
            </svg>
            <span class="ml-1 text-sm font-bold text-gray-500 md:ml-2">Малын эмчийн акт</span>
        </div>
    </li>
{% endblock %}
{% block content %}
    <div class="text-center mb-8">
        <h2 class="text-3xl font-extrabold text-gray-900">Мал эмнэлгийн бүртгэл 🩺</h2>
        <p class="mt-2 text-sm text-gray-600">Эмчилгээ болон хорогдлын мэдээллийг энд бүртгэнэ.</p>
    </div>
    <div class="max-w-6xl mx-auto mb-8 bg-white p-6 rounded-xl shadow-md">
        <h2 class="text-xl font-bold mb-4">🔍 Мал шүүж сонгох</h2>
        <div class="max-w-2xl mx-auto">
            <form method="get" class="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
                <div>
                    <label class="block text-sm font-bold text-gray-500 mb-1">Суурь:</label>
                    {% render_field filter.form.herd class="w-full p-1 rounded-xl border border-gray-300 text-sm" %}
                </div>
                <div>
                    <label class="block text-sm font-bold text-gray-500 mb-1">Үүлдэр сонгох:</label>
                    {% render_field filter.form.breed class="w-full p-1 rounded-xl border border-gray-300 text-sm" %}
                </div>
                <div>
                    <label class="block text-sm font-bold text-gray-500 mb-1">Нас</label>
                    {% render_field filter.form.age class="w-full p-1 rounded-xl border border-gray-300 text-sm" %}
                </div>
                <div>
                    <label class="block text-sm font-bold text-gray-500 mb-1">Хүйс сонгох:</label>
                    {% render_field  filter.form.gender class="w-full p-1 rounded-xl border border-gray-300 text-sm" %}
                </div>
                
                <div class="relative">
                    <div class="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none">
                        <i class="fa-solid fa-magnifying-glass text-gray-400"></i>
                    </div>
                    <input type="text" id="quickSearch" 
                        class="block w-full p-2 pl-10 text-sm text-gray-900 border border-gray-300 rounded-xl bg-white focus:ring-blue-500 focus:border-blue-500 shadow-sm" 
                        placeholder="Бирк эсвэл Чипний дугаараар шууд хайх...">
                </div>
                <button type="submit" class="bg-blue-600 text-white rounded-lg px-4 py-2 hover:bg-blue-700">🔍 Шүүх</button>
            </form>
        </div>

        <div class="max-w-7xl mx-auto flex flex-col lg:flex-row gap-6">
            <div class="lg:w-2/3">
                <form method="post" enctype="multipart/form-data" id="main-vet-form">
                    {% csrf_token %}
                    <div class="bg-white rounded-xl shadow-md border border-gray-200 overflow-hidden">
                        <div class="overflow-x-auto overflow-y-auto" style="max-height: 700px;">
                            <table class="min-w-full divide-y divide-gray-200">
                                <thead class="bg-gray-100 sticky top-0 z-30 shadow-sm">
                                    <tr>
                                        <th class="px-6 py-2 text-left">
                                            <input type="checkbox" id="selectAll" class="w-5 h-5 text-blue-600 rounded cursor-pointer">
                                        </th>
                                        <th class="px-3 py-1 text-left text-xs font-bold uppercase">Бирк / Чип</th>
                                        <th class="px-3 py-1 text-left text-xs font-bold uppercase">Сүрэг / Төлөв</th>
                                        <th class="px-3 py-1 text-left text-xs font-bold uppercase"> Хүйс / Нас / Үүлдэр</th>
                                    </tr>
                                </thead>
                                <tbody class="divide-y divide-gray-200">
                                    {% for cow in cows %}
                                    <tr>
                                        <td class="px-6 py-4">
                                            <input type="checkbox" name="checkbox" value="{{ cow.id }}" class="cow-checkbox w-5 h-5 text-blue-600 rounded cursor-pointer">
                                        </td>
                                        <td class="px-6 py-4 font-bold">{{ cow.birk }} <br> <span class="text-xs font-normal">{{ cow.chip }}</span></td>
                                        <td class="px-6 py-4 text-sm">{{ cow.herd.name }} <br> 
                                            <span class="px-2 py-0.5 rounded-full text-[10px] font-bold {% if cow.state == 'хэвийн' %}bg-green-100 text-green-700{% else %}bg-red-100 text-red-700{% endif %}">
                                                {{ cow.state|upper }}
                                            </span>
                                        </td>
                                        <td class="px-6 py-4 text-sm">{{ cow.gender }} / {{ cow.age_display }} <br> 
                                            <span class="px-2 py-0.5 rounded-full text-[10px] ">
                                                 {{ cow.breed|upper }}
                                            </span>
                                        </td>
                                    </tr>
                                    {% endfor %}
                                </tbody>
                            </table>
                        </div>

                        <div class="p-4 bg-gray-50 border-t flex justify-between items-center">
                            <span class="text-sm text-gray-600">Нийт {{ cows.paginator.count }} малаас {{ cows.start_index }}-{{ cows.end_index }}</span>
                            <div class="flex space-x-2">
                                {% if cows.has_previous %}
                                    <a href="?page={{ cows.previous_page_number }}" class="px-3 py-1 bg-white border rounded hover:bg-gray-100 text-sm">Өмнөх</a>
                                {% endif %}
                                <span class="px-3 py-1 font-bold text-blue-600">{{ cows.number }}</span>
                                {% if cows.has_next %}
                                    <a href="?page={{ cows.next_page_number }}" class="px-3 py-1 bg-white border rounded hover:bg-gray-100 text-sm">Дараах</a>
                                {% endif %}
                            </div>
                        </div>
                    </div>
                </form>
            </div>

            <div class="lg:w-1/3">
                <div class="sticky top-6">
                    <!-- bg-white rounded-xl shadow-md border border-gray-200 overflow-hidden -->
                    <div class="bg-white rounded-xl shadow-md border border-gray-200 overflow-hidden">
                        
                        <!-- Форм сонгох tab -->
                        <div class="flex border-b border-gray-200 bg-gray-50">
                            <button type="button" id="btn-illness-panel" onclick="showSidePanel('illness')"
                                class="side-tab flex-1 py-2.5 text-xs font-bold border-b-2 border-blue-600 text-blue-700 bg-white flex items-center justify-center gap-1.5">
                                <i class="fa-solid fa-stethoscope"></i> Өвчлөл
                            </button>
                            <button type="button" id="btn-vaccine-panel" onclick="showSidePanel('vaccine')"
                                class="side-tab flex-1 py-2.5 text-xs font-bold border-b-2 border-transparent text-gray-500 hover:bg-gray-50 flex items-center justify-center gap-1.5">
                                <i class="fa-solid fa-syringe text-green-500"></i> Вакцин
                            </button>
                            <button type="button" id="btn-parasite-panel" onclick="showSidePanel('parasite')"
                                class="side-tab flex-1 py-2.5 text-xs font-bold border-b-2 border-transparent text-gray-500 hover:bg-gray-50 flex items-center justify-center gap-1.5">
                                <i class="fa-solid fa-bug text-amber-500"></i> Паразит
                            </button>
                        </div>

                        <div class="p-5 overflow-y-auto" style="max-height: 680px;">
                            <!-- Сонгосон малын тоо badge -->
                            <div id="selected-badge" class="mb-4 bg-blue-50 text-blue-700 px-3 py-2 rounded-lg text-sm font-bold text-center">
                                Мал сонгогдоогүй байна
                            </div>
                        
                            <!-- ══════ ӨВЧЛӨЛ / ЭМЧИЛГЭЭ / ХОРОГДОЛ ══════ -->
                            <div id="illness-panel">
                                <input type="hidden" name="form_type" value="illness" form="main-vet-form">
                                <div class="space-y-3">
                                    <div>
                                        <label class="block text-xs font-bold text-gray-600 mb-1">Үйлдэл</label>
                                        {% render_field form.action_type form="main-vet-form" class="w-full rounded-xl border-gray-300 shadow-sm text-sm" %}
                                    </div>
                                    <div>
                                        <label class="block text-xs font-bold text-gray-600 mb-1">Онош / Шалтгаан</label>
                                        {% render_field form.diagnosis form="main-vet-form" class="w-full rounded-xl border-gray-300 shadow-sm text-sm" %}
                                    </div>
                                    <div>
                                        <label class="block text-xs font-bold text-gray-600 mb-1">Шинж тэмдэг</label>
                                        {% render_field form.symptoms form="main-vet-form" rows="2" class="w-full rounded-xl border border-gray-300 text-sm" %}
                                    </div>
                                    <div>
                                        <label class="block text-xs font-bold text-gray-600 mb-1">Эмчилгээ</label>
                                        {% render_field form.treatment form="main-vet-form" rows="2" class="w-full rounded-xl border border-gray-300 text-sm" %}
                                    </div>
                                    <div>
                                        <label class="block text-xs font-bold text-gray-600 mb-1">Огноо</label>
                                        <input type="date" name="discovered_date" form="main-vet-form" required 
                                            value="{% now 'Y-m-d' %}"
                                            class="w-full rounded-xl border-gray-300 shadow-sm text-sm p-2">
                                    </div>
                                    <div>
                                        <label class="block text-xs font-bold text-gray-600 mb-1">Эмчийн тэмдэглэл</label>
                                        {% render_field form.vet_notes form="main-vet-form" rows="2" class="w-full rounded-xl border border-gray-300 text-sm" %}
                                    </div>
                                    <button type="submit" id="submit-btn" form="main-vet-form" disabled 
                                        class="w-full mt-1 bg-blue-600 text-white font-black py-3 rounded-xl opacity-50 cursor-not-allowed transition-all shadow-lg text-sm">
                                        💾 МАЛ СОНГОНО УУ
                                    </button>
                                </div>
                            </div>
                            
                            <!-- ══════ ВАКЦИН ══════ -->
                            <div id="vaccine-panel" class="hidden">
                                <form method="post" id="vaccine-form" enctype="multipart/form-data">
                                    {% csrf_token %}
                                    <input type="hidden" name="form_type" value="vaccine">
                                    <div class="space-y-3">
                                        <div>
                                            <label class="block text-xs font-bold text-gray-600 mb-1">Вакцин</label>
                                            {% render_field vacc_form.vaccine class="w-full rounded-xl border-gray-300 shadow-sm text-sm" %}
                                    </div>
                                    <div>
                                        <label class="block text-xs font-bold text-gray-600 mb-1">Хийсэн огноо</label>
                                            {% render_field vacc_form.vaccinated_date class="w-full rounded-xl border-gray-300 shadow-sm text-sm" %}
                                        </div>
                                        <div>
                                            <label class="block text-xs font-bold text-gray-600 mb-1">Тун</label>
                                            {% render_field vacc_form.dose class="w-full rounded-xl border-gray-300 shadow-sm text-sm" %}
                                        </div>
                                        <div>
                                            <label class="block text-xs font-bold text-gray-600 mb-1">Эмчийн тэмдэглэл</label>
                                            {% render_field vacc_form.vet_notes rows="2" class="w-full rounded-xl border border-gray-300 text-sm" %}
                                        </div>
                                        <button type="submit" id="submit-vaccine-btn" disabled
                                            class="w-full mt-1 bg-green-600 text-white font-black py-3 rounded-xl opacity-50 cursor-not-allowed transition-all shadow-lg text-sm">
                                            💉 МАЛ СОНГОНО УУ
                                        </button>
                                    </div>
                                </form>
                            </div>

                            <!-- ══════ ПАРАЗИТ / ТУУЛГА ══════ -->
                            <div id="parasite-panel" class="hidden">
                                <form method="post" id="parasite-form">
                                    {% csrf_token %}
                                    <input type="hidden" name="form_type" value="parasite">
                                    <div class="space-y-3">
                                        <div>
                                            <label class="block text-xs font-bold text-gray-600 mb-1">Эмчилгээний төрөл</label>
                                            {% render_field parasite_form.treatment_type class="w-full rounded-xl border-gray-300 shadow-sm text-sm" %}
                                        </div>
                                        <div>
                                            <label class="block text-xs font-bold text-gray-600 mb-1">Эмийн нэр</label>
                                            {% render_field parasite_form.drug_name class="w-full rounded-xl border-gray-300 shadow-sm text-sm" %}
                                        </div>
                                        <div>
                                            <label class="block text-xs font-bold text-gray-600 mb-1">Тун</label>
                                            {% render_field parasite_form.dose class="w-full rounded-xl border-gray-300 shadow-sm text-sm" %}
                                        </div>
                                        <div>
                                            <label class="block text-xs font-bold text-gray-600 mb-1">Хийсэн огноо</label>
                                            {% render_field parasite_form.treated_date class="w-full rounded-xl border-gray-300 shadow-sm text-sm" %}
                                        </div>
                                        <div>
                                            <label class="block text-xs font-bold text-gray-600 mb-1">Давтан хийх огноо</label>
                                            {% render_field parasite_form.next_due_date class="w-full rounded-xl border-gray-300 shadow-sm text-sm" %}
                                        </div>
                                        <div>
                                            <label class="block text-xs font-bold text-gray-600 mb-1">Тэмдэглэл</label>
                                            {% render_field parasite_form.note rows="2" class="w-full rounded-xl border border-gray-300 text-sm" %}
                                        </div>
                                        <button type="submit" id="submit-parasite-btn" disabled
                                            class="w-full mt-1 bg-amber-500 text-white font-black py-3 rounded-xl opacity-50 cursor-not-allowed transition-all shadow-lg text-sm">
                                            🐛 МАЛ СОНГОНО УУ
                                        </button>
                                    </div>
                                </form>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <div class="max-w-6xl mx-auto mt-12 mb-20">
            <div class="bg-white rounded-2xl shadow-xl border border-gray-200 overflow-hidden">

                <!-- Tab товчлуурууд -->
                <div class="flex border-b border-gray-200 bg-gray-50">
                    <button onclick="switchTab('tab-records')" id="btn-tab-records"
                        class="tab-btn px-6 py-3 text-sm font-bold border-b-2 border-blue-600 text-blue-700 bg-white flex items-center gap-2">
                        <i class="fa-solid fa-camera-retro text-blue-400"></i> Бүртгэлүүд
                    </button>
                    <button onclick="switchTab('tab-report')" id="btn-tab-report"
                        class="tab-btn px-6 py-3 text-sm font-bold border-b-2 border-transparent text-gray-500 hover:text-gray-700 flex items-center gap-2">
                        <i class="fa-solid fa-chart-bar text-purple-400"></i> Тайлан &amp; График
                    </button>
                </div>

                <!-- TAB 1: Бүртгэлүүд -->
                <div id="tab-records" class="tab-content">

                    <div class="bg-gradient-to-r from-gray-800 to-gray-700 px-6 py-3 flex items-center justify-between">
                        <h3 class="text-white font-bold flex items-center">
                            <i class="fa-solid fa-camera-retro mr-2 text-blue-400"></i> Эмчийн бүртгэлүүдэд зураг хавсаргах
                        </h3>
                        <span class="text-xs text-gray-300">Нийт: {{ today_records.count }}</span>
                    </div>
                
                    <div id="image-modal" class="fixed inset-0 z-50 hidden overflow-y-auto bg-black bg-opacity-50 backdrop-blur-sm">
                        <div class="flex items-center justify-center min-h-screen p-4">
                            <div class="bg-white rounded-3xl shadow-2xl w-full max-w-2xl overflow-hidden">
                                <div class="bg-blue-600 p-6 text-white flex justify-between items-center">
                                    <h3 class="text-xl font-black uppercase tracking-wider">
                                        <i class="fa-solid fa-images mr-2"></i> Зураг ба Тайлбар оруулах
                                    </h3>
                                    <button onclick="closeImageModal()" class="hover:rotate-90 transition-transform">
                                        <i class="fa-solid fa-xmark text-2xl"></i>
                                    </button>
                                </div>

                                <div id="modal-image-list" class="p-6 space-y-4 max-h-[60vh] overflow-y-auto">
                                    </div>

                                <div class="p-6 bg-gray-50 border-t flex justify-end space-x-3">
                                    <button onclick="closeImageModal()" class="px-6 py-2 text-gray-500 font-bold hover:bg-gray-200 rounded-xl">Болих</button>
                                    <button id="final-upload-btn" class="px-8 py-2 bg-blue-600 text-white font-black rounded-xl hover:bg-blue-700 shadow-lg shadow-blue-200 transition-all">
                                        БҮГДИЙГ ХАДГАЛАХ
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="bg-white p-4 rounded-xl shadow-sm border border-gray-100 mb-6">
                        <form method="GET" class="flex flex-wrap items-end gap-4">
                            <div>
                                <label class="block text-[10px] font-bold text-gray-400 uppercase mb-1">Эхлэх огноо</label>
                                <input type="date" name="start_date" value="{{ start_date }}" 
                                    class="bg-gray-50 border border-gray-200 text-gray-900 text-sm rounded-lg focus:ring-blue-500 focus:border-blue-500 block p-2">
                            </div>
                            <div>
                                <label class="block text-[10px] font-bold text-gray-400 uppercase mb-1">Дуусах огноо</label>
                                <input type="date" name="end_date" value="{{ end_date }}" 
                                    class="bg-gray-50 border border-gray-200 text-gray-900 text-sm rounded-lg focus:ring-blue-500 focus:border-blue-500 block p-2">
                            </div>
                            <button type="submit" class="bg-blue-600 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded-lg text-sm transition-colors">
                                <i class="fa-solid fa-magnifying-glass mr-2"></i> Шүүх
                            </button>
                            <a href="{% url 'add_vet_visit' %}" class="bg-gray-100 hover:bg-gray-200 text-gray-600 font-bold py-2 px-4 rounded-lg text-sm transition-colors">
                                Цэвэрлэх
                            </a>
                        </form>
                    </div>

                    <div class="overflow-x-auto">
                        <table class="min-w-full divide-y divide-gray-200">
                            <thead class="bg-gray-50 text-[11px] uppercase font-bold text-gray-500">
                                <tr>
                                    <th class="px-6 py-3 text-left">Мал (Бирк)</th>
                                    <th class="px-6 py-3 text-left">Сонгосон хугацаан дахь онош / Эмчилгээ</th>
                                    <th class="px-6 py-3 text-center">Зургууд</th>
                                    <th class="px-6 py-3 text-center">Төлөв</th>
                                    <th class="px-6 py-3 text-right">Түүх</th>
                                </tr>
                            </thead>
                            <tbody class="bg-white divide-y divide-gray-100">
                                {% regroup today_records by cattle.birk as cattle_groups %}
                                {% for group in cattle_groups %}
                                    {% with latest=group.list.0 %}
                                        <tr class="hover:bg-blue-50/50 transition-colors">
                                            <td class="px-6 py-4 whitespace-nowrap">
                                                <span class="font-black text-blue-900 text-lg">#{{ latest.cattle.birk }}</span>
                                                <div class="text-[10px] text-gray-400 font-normal italic">Сүүлийн үзлэг: {{ latest.discovered_date|date:"Y.m.d" }}</div>
                                            </td>
                                            
                                            <td class="px-6 py-4">
                                                {% if latest.diagnosis %}
                                                    <div class="text-sm font-bold text-gray-800">{{ latest.diagnosis }}</div>
                                                {% elif latest.vaccine %}
                                                    <div class="text-sm font-bold text-gray-800">{{ latest.vaccine }} <span class="badge-blue">Вакцин</span></div>
                                                {% endif %}
                                                <div class="text-[10px] text-blue-500 font-medium">{{ group.list|length }} удаа үзлэг хийсэн</div>
                                            </td>
                                            
                                            <td class="px-6 py-4 text-center">
                                                <div class="flex justify-center -space-x-2">
                                                    {% for rec in group.list %}
                                                        {% if rec.health_images.exists %}
                                                            <img src="{{ rec.health_images.last.image.url }}" class="h-8 w-8 rounded-full ring-2 ring-white object-cover shadow-sm">
                                                        {% endif %}
                                                    {% endfor %}
                                                </div>
                                            </td>
                                            
                                            <td class="px-6 py-4 text-center">
                                                <select onchange="updateRecordStatus('{{ latest.id }}', this.value)"
                                                    id="status-select-{{ latest.id }}"
                                                    class="text-[10px] font-bold rounded-lg border-gray-200 focus:ring-blue-500 p-1 
                                                    {% if latest.status == 'recovered' %}bg-green-50 text-green-700 border-green-200
                                                    {% elif latest.status == 'quarantine' %}bg-purple-50 text-purple-700 border-purple-200
                                                    {% else %}bg-orange-50 text-orange-700 border-orange-200{% endif %}">
                                                    <option value="sick" {% if latest.status == 'sick' %}selected{% endif %}>🕒 ӨВЧТЭЙ</option>
                                                    <option value="treating" {% if latest.status == 'treating' %}selected{% endif %}>💊 ЭМЧИЛЖ БУЙ</option>
                                                    <option value="recovered" {% if latest.status == 'recovered' %}selected{% endif %}>✅ ЭМЧЛЭГДСЭН</option>
                                                    <option value="quarantine" {% if latest.status == 'quarantine' %}selected{% endif %}>🚫 ТУСГААРЛАСАН</option>
                                                </select>
                                            </td>
                                            
                                            <td class="px-6 py-4 text-right">
                                                <button onclick="toggleDetail('history-{{ latest.cattle.id }}')" 
                                                        class="bg-blue-50 text-blue-600 px-3 py-1 rounded-md text-xs font-black uppercase hover:bg-blue-600 hover:text-white transition-all">
                                                    Түүх <i class="fa-solid fa-chevron-down ml-1 transition-transform" id="icon-{{ latest.cattle.id }}"></i>
                                                </button>
                                            </td>
                                        </tr>

                                        <tr id="history-{{ latest.cattle.id }}" class="hidden bg-gray-50 border-l-4 border-blue-500">
                                            <td colspan="5" class="px-8 py-6">
                                                <div class="space-y-4">
                                                    {% for history in group.list %}
                                                    <div class="flex items-center gap-6 p-3 bg-white rounded-lg border border-gray-100 shadow-sm">
                                                        <div class="w-32 flex-shrink-0">
                                                            <div class="text-[10px] font-black text-blue-500 uppercase">{{ history.discovered_date|date:"Y.m.d" }}</div>
                                                            {% if history.diagnosis %}
                                                                <div class="text-xs font-bold text-gray-800 mt-1">{{ history.diagnosis }}</div>
                                                            {% else %}
                                                                <div class="text-xs font-bold text-gray-800 mt-1">{{ history.vaccine }}</div>
                                                            {% endif %}
                                                        </div>

                                                        <div class="flex-1">
                                                            <p class="text-[11px] text-gray-600 leading-relaxed">{{ history.treatment|default:"Эмчилгээний тайлбар байхгүй..." }}</p>
                                                        </div>
                                                        <div class="flex-1">
                                                            <p class="text-[11px] text-gray-600 leading-relaxed">{{ history.vet_notes|default:"Эмчийн тэмдэглэл байхгүй..." }}</p>
                                                        </div>

                                                        <div class="flex items-center gap-1">
                                                            <div id="img-container-{{ history.id }}" class="flex gap-1">
                                                                {% if history.health_images.all %}
                                                                    {% for img in history.health_images.all %}
                                                                        <div class="relative group" id="img-wrapper-{{ img.id }}">
                                                                            <img src="{{ img.image.url }}" 
                                                                                onclick="showImageDetail('{{ img.image.url }}', '{{ img.caption|escapejs }}', '{{ img.id }}', 'health')"
                                                                                class="h-12 w-12 rounded object-cover cursor-zoom-in border border-gray-200 hover:scale-105 transition-transform">
                                                                            <button onclick="manageImage('delete', '{{ img.id }}', 'health')" class="absolute -top-1 -right-1 bg-red-500 text-white rounded-full w-4 h-4 text-[8px] opacity-0 group-hover:opacity-100 transition-opacity">
                                                                                <i class="fa-solid fa-x"></i>
                                                                            </button>
                                                                        </div>
                                                                    {% endfor %}
                                                                {% else %}
                                                                    <span class="text-gray-400 text-xs italic">Зураггүй</span>
                                                                {% endif %}
                                                            </div>
                                                            
                                                            <label class="cursor-pointer inline-block">
                                                                <span class="bg-blue-50 text-blue-600 border-blue-100 hover:bg-blue-600 hover:text-white px-3 py-2 rounded-xl text-xs font-bold transition-all shadow-sm border">
                                                                    <i class="fa-solid fa-plus"></i>
                                                                </span>
                                                                <input type="file" class="hidden" accept="image/*" multiple 
                                                                   onchange="manageImage('upload', this, 'health', '{{ history.id }}')">
                                                            </label>
                                                        </div>
                                                        <div class="flex items-left gap-2">
                                                            <p class="text-[11px] text-gray-600 leading-relaxed">{{ history.status|default:"Эмчийн тайлбар байхгүй..." }}</p>
                                                        </div>
                                                    </div>
                                                    {% endfor %}
                                                </div>
                                            </td>
                                        </tr>
                                    {% endwith %}
                                {% endfor %}
                            </tbody>
                        </table>
                    </div><!-- /health records overflow-x-auto -->
                    
                    <!-- ══════ ХОРОГДЛЫН БҮРТГЭЛ ══════ -->
                    <div class="mt-6">
                        <div class="bg-gradient-to-r from-red-800 to-red-700 px-6 py-3 flex items-center justify-between">
                            <h3 class="text-white font-bold flex items-center gap-2">
                                <i class="fa-solid fa-skull text-red-200"></i> Хорогдлын бүртгэл
                            </h3>
                            <span class="text-xs text-red-200">Нийт: {{ exit_records.count }}</span>
                        </div>

                        <!-- Exit зураг upload modal -->
                        <div id="exit-image-modal" class="fixed inset-0 z-50 hidden bg-black bg-opacity-50 backdrop-blur-sm overflow-y-auto">
                            <div class="flex items-center justify-center min-h-screen p-4">
                                <div class="bg-white rounded-3xl shadow-2xl w-full max-w-2xl overflow-hidden">
                                    <div class="bg-red-700 p-5 text-white flex justify-between items-center">
                                        <h3 class="font-black uppercase tracking-wide flex items-center gap-2">
                                            <i class="fa-solid fa-images"></i> Актад зураг хавсаргах
                                        </h3>
                                        <button onclick="closeExitModal()" class="hover:rotate-90 transition-transform">
                                            <i class="fa-solid fa-xmark text-xl"></i>
                                        </button>
                                    </div>
                                    <div id="exit-modal-image-list" class="p-5 space-y-3 max-h-[55vh] overflow-y-auto"></div>
                                    <div class="p-5 bg-gray-50 border-t flex justify-end gap-3">
                                        <button onclick="closeExitModal()" class="px-5 py-2 text-gray-500 font-bold hover:bg-gray-200 rounded-xl">Болих</button>
                                        <button id="exit-final-upload-btn" class="px-7 py-2 bg-red-600 text-white font-black rounded-xl hover:bg-red-700 shadow-md">
                                            ХАДГАЛАХ
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div class="overflow-x-auto border border-red-100 rounded-b-xl">
                            <table class="min-w-full divide-y divide-red-100">
                                <thead class="bg-red-50 text-[11px] uppercase font-bold text-red-500">
                                    <tr>
                                        <th class="px-5 py-3 text-left">Мал (Бирк)</th>
                                        <th class="px-5 py-3 text-left">Хорогдлын төрөл</th>
                                        <th class="px-5 py-3 text-left">Шалтгаан / Онош</th>
                                        <th class="px-5 py-3 text-left">Малын эмч</th>
                                        <th class="px-5 py-3 text-left">Огноо</th>
                                        <th class="px-5 py-3 text-center">Зургууд</th>
                                        <th class="px-5 py-3 text-center">Үйлдэл</th>
                                    </tr>
                                </thead>
                                <tbody class="bg-white divide-y divide-red-50">
                                    {% for exit in exit_records %}
                                        <tr class="hover:bg-red-50/40 transition-colors">
                                            <td class="px-5 py-3">
                                                <span class="font-black text-red-800">#{{ exit.cow.birk }}</span>
                                                <div class="text-[10px] text-gray-400">{{ exit.cow.chip|default:"Чипгүй" }}</div>
                                            </td>
                                            <td class="px-5 py-3">
                                                <span class="text-[10px] font-bold px-2 py-1 rounded-full
                                                    {% if exit.exit_type == 'DEATH' %}bg-red-100 text-red-700
                                                    {% elif exit.exit_type == 'SLAUGHTER' %}bg-gray-100 text-gray-700
                                                    {% elif exit.exit_type == 'SALE' %}bg-blue-100 text-blue-700
                                                    {% else %}bg-yellow-100 text-yellow-700{% endif %}">
                                                    {{ exit.get_exit_type_display }}
                                                </span>
                                            </td>
                                            <td class="px-5 py-3 text-xs text-gray-600 max-w-[180px]">
                                                <div class="truncate" title="{{ exit.reason }}">{{ exit.reason|default:"—" }}</div>
                                                <div class="text-[10px] text-gray-400 font-mono mt-0.5">{{ exit.document_no }}</div>
                                            </td>
                                            <td class="px-5 py-3 text-xs text-gray-600">
                                                {{ exit.approved_by_vet.get_full_name|default:exit.approved_by_vet.username|default:"—" }}
                                            </td>
                                            <td class="px-5 py-3 text-sm text-gray-600">{{ exit.date|date:"Y.m.d" }}</td>
                                            <td class="px-5 py-3">
                                                <div class="flex justify-center items-center gap-1 flex-wrap">
                                                    <div id="exit-img-container-{{ exit.id }}" class="flex gap-1">
                                                        {% for img in exit.exit_images.all %}
                                                        <div class="relative group" id="exit-img-wrapper-{{ img.id }}">
                                                            <img src="{{ img.image.url }}"
                                                                onclick="showImageDetail('{{ img.image.url }}', '{{ img.caption|escapejs }}', '{{ img.id }}', 'exit')"
                                                                class="h-10 w-10 rounded object-cover cursor-zoom-in border border-red-200 hover:scale-105 transition-transform">
                                                            <button onclick="manageImage('delete', '{{ img.id }}', 'exit')"
                                                                id="btn-delete-{{ img.id }}"
                                                                class="absolute -top-1 -right-1 bg-red-500 text-white rounded-full w-4 h-4 text-[8px] opacity-0 group-hover:opacity-100 transition-opacity">
                                                                <i class="fa-solid fa-x"></i>
                                                            </button>
                                                        </div>
                                                        {% empty %}
                                                            <span class="text-gray-400 text-[10px] italic">Зураггүй</span>
                                                        {% endfor %}
                                                    </div>
                                                    <label class="cursor-pointer ml-1">
                                                        <span class="bg-red-50 text-red-500 border border-red-100 hover:bg-red-500 hover:text-white px-2 py-1.5 rounded-lg text-[10px] font-bold transition-all">
                                                            <i class="fa-solid fa-plus"></i>
                                                        </span>
                                                        <input type="file" class="hidden" accept="image/*" multiple
                                                            onchange="manageImage('upload', this, 'exit', '{{ exit.id }}')">
                                                    </label>
                                                </div>
                                            </td>
                                            <td class="px-5 py-3 text-center">
                                                <a href="{% url 'exit_act_pdf' exit.id %}"
                                                class="inline-flex items-center gap-1 bg-gray-800 hover:bg-gray-900 text-white px-3 py-1.5 rounded-lg text-xs font-bold transition-all shadow-sm">
                                                    <i class="fa-solid fa-file-pdf text-red-300"></i> PDF
                                                </a>
                                            </td>
                                        </tr>
                                    {% empty %}
                                        <tr>
                                            <td colspan="7" class="px-6 py-8 text-center text-gray-400">
                                                <i class="fa-solid fa-skull text-3xl mb-2 block opacity-20"></i>
                                                Сонгосон хугацаанд хорогдлын бүртгэл олдсонгүй
                                            </td>
                                        </tr>
                                    {% endfor %}
                                </tbody>
                            </table>
                        </div>
                    </div><!-- /хорогдлын бүртгэл -->
                    
                </div><!-- /tab-records -->

                <!-- ===== TAB 2: Тайлан & График ===== -->
                <div id="tab-report" class="tab-content hidden">
                    <!-- Огноо шүүлтүүр -->
                    <div class="p-4 bg-gray-50 border-b border-gray-100">
                        <form method="GET" class="flex flex-wrap items-end gap-3" id="report-filter-form">
                        <div>
                            <label class="block text-[10px] font-bold text-gray-400 uppercase mb-1">Эхлэх огноо</label>
                            <input type="date" name="start_date" value="{{ start_date }}"
                            class="bg-white border border-gray-200 text-gray-900 text-sm rounded-lg p-2 focus:ring-blue-500 focus:border-blue-500">
                        </div>
                        <div>
                            <label class="block text-[10px] font-bold text-gray-400 uppercase mb-1">Дуусах огноо</label>
                            <input type="date" name="end_date" value="{{ end_date }}"
                            class="bg-white border border-gray-200 text-gray-900 text-sm rounded-lg p-2 focus:ring-blue-500 focus:border-blue-500">
                        </div>
                        <input type="hidden" name="tab" value="tab-report">
                        <button type="submit" class="bg-blue-600 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded-lg text-sm">
                            <i class="fa-solid fa-magnifying-glass mr-1"></i> Шүүх
                        </button>
                        <a href="{% url 'add_vet_visit' %}?tab=tab-report" class="bg-gray-100 hover:bg-gray-200 text-gray-600 font-bold py-2 px-4 rounded-lg text-sm">
                            Цэвэрлэх
                        </a>
                        </form>
                    </div>

                    <!-- Дүгнэлт карт -->
                    <div class="grid grid-cols-2 md:grid-cols-4 gap-4 p-4 border-b border-gray-100 bg-white">
                        <div class="bg-orange-50 border border-orange-100 rounded-xl p-4 text-center">
                        <div class="text-3xl font-black text-orange-600">{{ status_dict.sick|default:"0" }}</div>
                        <div class="text-[11px] font-bold text-gray-500 mt-1">🕒 Эмчилгээтэй</div>
                        </div>
                        <div class="bg-green-50 border border-green-100 rounded-xl p-4 text-center">
                        <div class="text-3xl font-black text-green-600">{{ status_dict.recovered|default:"0" }}</div>
                        <div class="text-[11px] font-bold text-gray-500 mt-1">✅ Эдгэрсэн</div>
                        </div>
                        <div class="bg-blue-50 border border-blue-100 rounded-xl p-4 text-center">
                        <div class="text-3xl font-black text-blue-600">{{ vaccinated_records.count }}</div>
                        <div class="text-[11px] font-bold text-gray-500 mt-1">💉 Вакцинжуулсан</div>
                        </div>
                        <div class="bg-red-50 border border-red-100 rounded-xl p-4 text-center">
                        <div class="text-3xl font-black text-red-600">{{ exit_records.count }}</div>
                        <div class="text-[11px] font-bold text-gray-500 mt-1">💀 Хорогдол</div>
                        </div>
                    </div>

                    <!-- Графикууд -->
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-4 p-4 border-b border-gray-100 bg-gray-50">
                        <div class="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
                        <div class="text-xs font-bold text-gray-500 uppercase mb-3 flex items-center gap-2">
                            <i class="fa-solid fa-stethoscope text-orange-400"></i> Оношоор — өвчлөлийн тоо
                        </div>
                        <canvas id="chart-diagnosis" height="220"></canvas>
                        </div>
                        <div class="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
                        <div class="text-xs font-bold text-gray-500 uppercase mb-3 flex items-center gap-2">
                            <i class="fa-solid fa-syringe text-green-400"></i> Вакцинаар — хийгдсэн тоо
                        </div>
                        <canvas id="chart-vaccine" height="220"></canvas>
                        </div>
                        <div class="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
                        <div class="text-xs font-bold text-gray-500 uppercase mb-3 flex items-center gap-2">
                            <i class="fa-solid fa-skull text-red-400"></i> Хорогдлын төрлөөр
                        </div>
                        <canvas id="chart-exit" height="220"></canvas>
                        </div>
                        <div class="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
                        <div class="text-xs font-bold text-gray-500 uppercase mb-3 flex items-center gap-2">
                            <i class="fa-solid fa-circle-half-stroke text-blue-400"></i> Нийт бүртгэлийн төлөв
                        </div>
                        <canvas id="chart-status" height="220"></canvas>
                        </div>
                    </div>

                    <!-- Нэгдсэн хүснэгт: 3 хэсэгтэй -->
                    <div class="p-4 space-y-6">

                        <!-- Вакцин хүснэгт -->
                        <div>
                        <div class="flex items-center gap-2 mb-2">
                            <i class="fa-solid fa-syringe text-green-500"></i>
                            <span class="text-sm font-black text-gray-800 uppercase tracking-wide">Вакцинтай мал</span>
                            <span class="bg-green-100 text-green-700 text-[10px] font-black px-2 py-0.5 rounded-full">{{ vaccinated_records.count }}</span>
                        </div>
                        <div class="overflow-x-auto rounded-xl border border-gray-200">
                            <table class="min-w-full divide-y divide-gray-100 text-sm">
                            <thead class="bg-green-50 text-[10px] uppercase font-bold text-gray-500">
                                <tr>
                                <th class="px-4 py-2 text-left">Бирк</th>
                                <th class="px-4 py-2 text-left">Вакцин</th>
                                <th class="px-4 py-2 text-left">Сүрэг</th>
                                <th class="px-4 py-2 text-left">Огноо</th>
                                <th class="px-4 py-2 text-left">Тэмдэглэл</th>
                                </tr>
                            </thead>
                            <tbody class="bg-white divide-y divide-gray-50">
                                {% for rec in vaccinated_records %}
                                    <tr class="hover:bg-green-50/50">
                                    <td class="px-4 py-2 font-black text-blue-900">#{{ rec.cattle.birk }}</td>
                                    <td class="px-4 py-2">
                                        <span class="bg-green-100 text-green-800 text-xs font-bold px-2 py-0.5 rounded-lg">{{ rec.vaccine.name }}</span>
                                    </td>
                                    <td class="px-4 py-2 text-gray-600">{{ rec.cattle.herd.name|default:"—" }}</td>
                                    <td class="px-4 py-2 text-gray-600">{{ rec.discovered_date|date:"Y.m.d" }}</td>
                                    <td class="px-4 py-2 text-gray-400 text-xs truncate max-w-[160px]">{{ rec.vet_notes|default:"—" }}</td>
                                    </tr>
                                {% empty %}
                                    <tr><td colspan="5" class="px-4 py-6 text-center text-gray-400 text-xs">Бүртгэл олдсонгүй</td></tr>
                                {% endfor %}
                            </tbody>
                            </table>
                        </div>
                        </div>

                        <!-- Өвчлөл / Эмчилгээ хүснэгт -->
                        <div>
                        <div class="flex items-center gap-2 mb-2">
                            <i class="fa-solid fa-heart-pulse text-orange-500"></i>
                            <span class="text-sm font-black text-gray-800 uppercase tracking-wide">Өвчлөл / Эмчилгээ</span>
                            <span class="bg-orange-100 text-orange-700 text-[10px] font-black px-2 py-0.5 rounded-full">{{ illness_records.count }}</span>
                        </div>
                        <div class="overflow-x-auto rounded-xl border border-gray-200">
                            <table class="min-w-full divide-y divide-gray-100 text-sm">
                            <thead class="bg-orange-50 text-[10px] uppercase font-bold text-gray-500">
                                <tr>
                                <th class="px-4 py-2 text-left">Бирк</th>
                                <th class="px-4 py-2 text-left">Онош</th>
                                <th class="px-4 py-2 text-left">Шинж тэмдэг</th>
                                <th class="px-4 py-2 text-left">Эмчилгээ</th>
                                <th class="px-4 py-2 text-center">Төлөв</th>
                                <th class="px-4 py-2 text-left">Огноо</th>
                                </tr>
                            </thead>
                            <tbody class="bg-white divide-y divide-gray-50">
                                {% for rec in illness_records %}
                                    <tr class="hover:bg-orange-50/50">
                                    <td class="px-4 py-2">
                                        <span class="font-black text-blue-900">#{{ rec.cattle.birk }}</span>
                                        <div class="text-[10px] text-gray-400">{{ rec.cattle.herd.name|default:"" }}</div>
                                    </td>
                                    <td class="px-4 py-2">
                                        <span class="bg-orange-100 text-orange-800 text-xs font-bold px-2 py-0.5 rounded-lg">{{ rec.diagnosis.name }}</span>
                                    </td>
                                    <td class="px-4 py-2 text-xs text-gray-500 max-w-[120px] truncate" title="{{ rec.symptoms }}">{{ rec.symptoms|default:"—" }}</td>
                                    <td class="px-4 py-2 text-xs text-gray-500 max-w-[120px] truncate" title="{{ rec.treatment }}">{{ rec.treatment|default:"—" }}</td>
                                    <td class="px-4 py-2 text-center">
                                        <span class="text-[10px] font-bold px-2 py-0.5 rounded-full
                                        {% if rec.status == 'recovered' %}bg-green-100 text-green-700
                                        {% elif rec.status == 'died' %}bg-red-100 text-red-700
                                        {% elif rec.status == 'quarantine' %}bg-purple-100 text-purple-700
                                        {% else %}bg-orange-100 text-orange-700{% endif %}">
                                        {{ rec.get_status_display }}
                                        </span>
                                    </td>
                                    <td class="px-4 py-2 text-gray-600">{{ rec.discovered_date|date:"Y.m.d" }}</td>
                                    </tr>
                                {% empty %}
                                    <tr><td colspan="6" class="px-4 py-6 text-center text-gray-400 text-xs">Бүртгэл олдсонгүй</td></tr>
                                {% endfor %}
                            </tbody>
                            </table>
                        </div>
                        </div>

                        <!-- Хорогдол хүснэгт -->
                        <div>
                        <div class="flex items-center gap-2 mb-2">
                            <i class="fa-solid fa-skull text-red-500"></i>
                            <span class="text-sm font-black text-gray-800 uppercase tracking-wide">Хорогдол</span>
                            <span class="bg-red-100 text-red-700 text-[10px] font-black px-2 py-0.5 rounded-full">{{ exit_records.count }}</span>
                        </div>
                        <div class="overflow-x-auto rounded-xl border border-gray-200">
                            <table class="min-w-full divide-y divide-gray-100 text-sm">
                            <thead class="bg-red-50 text-[10px] uppercase font-bold text-gray-500">
                                <tr>
                                <th class="px-4 py-2 text-left">Бирк / Чип</th>
                                <th class="px-4 py-2 text-left">Хорогдлын төрөл</th>
                                <th class="px-4 py-2 text-left">Шалтгаан</th>
                                <th class="px-4 py-2 text-left">Малын эмч</th>
                                <th class="px-4 py-2 text-left">Актын №</th>
                                <th class="px-4 py-2 text-left">Огноо</th>
                                </tr>
                            </thead>
                            <tbody class="bg-white divide-y divide-gray-50">
                                {% for ex in exit_records %}
                                <tr class="hover:bg-red-50/50">
                                <td class="px-4 py-2">
                                    <span class="font-black text-blue-900">#{{ ex.cow.birk }}</span>
                                    <div class="text-[10px] text-gray-400">{{ ex.cow.chip|default:"Чипгүй" }}</div>
                                </td>
                                <td class="px-4 py-2">
                                    <span class="text-[10px] font-bold px-2 py-0.5 rounded-full
                                    {% if ex.exit_type == 'DEATH' %}bg-red-100 text-red-700
                                    {% elif ex.exit_type == 'SLAUGHTER' %}bg-gray-100 text-gray-700
                                    {% elif ex.exit_type == 'SALE' %}bg-blue-100 text-blue-700
                                    {% else %}bg-yellow-100 text-yellow-700{% endif %}">
                                    {{ ex.get_exit_type_display }}
                                    </span>
                                </td>
                                <td class="px-4 py-2 text-xs text-gray-500 max-w-[160px] truncate" title="{{ ex.reason }}">{{ ex.reason|default:"—" }}</td>
                                <td class="px-4 py-2 text-gray-600 text-xs">{{ ex.approved_by_vet.get_full_name|default:ex.approved_by_vet.username|default:"—" }}</td>
                                <td class="px-4 py-2 text-xs font-mono text-gray-400">{{ ex.document_no }}</td>
                                <td class="px-4 py-2 text-gray-600">{{ ex.date|date:"Y.m.d" }}</td>
                                </tr>
                                {% empty %}
                                <tr><td colspan="6" class="px-4 py-6 text-center text-gray-400 text-xs">Бүртгэл олдсонгүй</td></tr>
                                {% endfor %}
                            </tbody>
                            </table>
                        </div>
                        </div>

                        <!-- Паразит / Туулга хүснэгт -->
                        <div>
                        <div class="flex items-center gap-2 mb-2">
                            <i class="fa-solid fa-bug text-amber-500"></i>
                            <span class="text-sm font-black text-gray-800 uppercase tracking-wide">Паразитын эмчилгээ</span>
                            <span class="bg-amber-100 text-amber-700 text-[10px] font-black px-2 py-0.5 rounded-full">{{ parasite_records.count }}</span>
                        </div>
                        <div class="overflow-x-auto rounded-xl border border-gray-200">
                            <table class="min-w-full divide-y divide-gray-100 text-sm">
                            <thead class="bg-amber-50 text-[10px] uppercase font-bold text-gray-500">
                                <tr>
                                <th class="px-4 py-2 text-left">Бирк</th>
                                <th class="px-4 py-2 text-left">Эмийн нэр</th>
                                <th class="px-4 py-2 text-left">Төрөл</th>
                                <th class="px-4 py-2 text-left">Тун</th>
                                <th class="px-4 py-2 text-left">Хийсэн огноо</th>
                                <th class="px-4 py-2 text-left">Давтах огноо</th>
                                <th class="px-4 py-2 text-left">Тэмдэглэл</th>
                                </tr>
                            </thead>
                            <tbody class="bg-white divide-y divide-gray-50">
                                {% for rec in parasite_records %}
                                <tr class="hover:bg-amber-50/50">
                                <td class="px-4 py-2">
                                    <span class="font-black text-blue-900">#{{ rec.animal.birk|default:rec.animal.tag_number|default:"—" }}</span>
                                    <div class="text-[10px] text-gray-400">{{ rec.animal.herd.name|default:"" }}</div>
                                </td>
                                <td class="px-4 py-2">
                                    <span class="bg-amber-100 text-amber-800 text-xs font-bold px-2 py-0.5 rounded-lg">{{ rec.drug_name }}</span>
                                </td>
                                <td class="px-4 py-2 text-xs text-gray-500">{{ rec.get_treatment_type_display }}</td>
                                <td class="px-4 py-2 text-xs text-gray-500">{{ rec.dose|default:"—" }}</td>
                                <td class="px-4 py-2 text-gray-600">{{ rec.treated_date|date:"Y.m.d" }}</td>
                                <td class="px-4 py-2">
                                    {% if rec.next_due_date %}
                                        <span class="text-[10px] font-bold px-2 py-0.5 rounded-full
                                            {% now "Y-m-d" as today_str %}
                                            {% if rec.next_due_date|date:"Y-m-d" <= today_str %}bg-red-100 text-red-700{% else %}bg-blue-100 text-blue-700{% endif %}">
                                            {{ rec.next_due_date|date:"Y.m.d" }}
                                        </span>
                                    {% else %}—{% endif %}
                                </td>
                                <td class="px-4 py-2 text-xs text-gray-400 max-w-[120px] truncate" title="{{ rec.note }}">{{ rec.note|default:"—" }}</td>
                                </tr>
                                {% empty %}
                                <tr><td colspan="7" class="px-4 py-6 text-center text-gray-400 text-xs">Бүртгэл олдсонгүй</td></tr>
                                {% endfor %}
                            </tbody>
                            </table>
                        </div>
                        </div>

                    </div><!-- /p-4 tables -->
                </div><!-- /tab-report -->

            </div><!-- /card -->
        </div><!-- /max-w-6xl -->
    </div><!-- /block content -->

    <script>
        // let currentFiles = []; 
        // let activeRecordId = null;
        let selectedCowIds = JSON.parse(localStorage.getItem('selectedCowIds')) || [];
       
        function showImageDetail(url, caption, imgId, ctype) {
            const modal = document.createElement('div');
            modal.id = "detail-modal";
            modal.className = "fixed inset-0 z-[60] flex items-center justify-center bg-black bg-opacity-90 p-4";
            
            modal.innerHTML = `
                <div class="max-w-full max-h-full flex flex-col items-center">
                    <img src="${url}" class="max-w-full max-h-[70vh] rounded-lg shadow-2xl">
                    <div class="mt-4 bg-white p-6 rounded-2xl w-full max-w-sm">
                        <label class="block text-xs font-bold text-gray-400 mb-2 uppercase text-center">Тайлбар засах</label>
                        <textarea id="edit-caption-input" 
                                class="w-full rounded-xl border-gray-200 focus:ring-blue-500 focus:border-blue-500 py-2 text-sm text-gray-900" 
                                rows="3">${caption || ''}</textarea>
                        
                        <div class="mt-4 flex space-x-2">
                            <button onclick="document.getElementById('detail-modal').remove()" 
                                    class="flex-1 px-4 py-2 text-gray-500 font-bold hover:bg-gray-100 rounded-xl transition-all text-sm">Хаах</button>
                            <button id="save-caption-btn" 
                                    onclick="saveAndCloseModal('${imgId}', '${ctype}')"
                                    class="flex-1 px-4 py-2 bg-blue-600 text-white font-bold rounded-xl hover:bg-blue-700 shadow-md transition-all text-sm">
                                Хадгалах
                            </button>
                        </div>
                    </div>
                </div>
            `;
            document.body.appendChild(modal);
        }

        // Модал доторх хадгалах товчлуур дээр ашиглах туслах функц
        function saveAndCloseModal(imgId, ctype) {
            // 1. Нэгдсэн manageImage функцийг дуудаж баазад хадгална
            manageImage('update_caption', imgId, ctype);
            
            // // 2. Модалыг хаана
            // const modal = document.getElementById('detail-modal');
            // if (modal) modal.remove();
        }

        // --- МАЛ СОНГОХ БОЛОН ХАЙЛТЫН ХЭСЭГ ---
        function updateCheckboxes() {
            document.querySelectorAll('.cow-checkbox').forEach(checkbox => {
                if (selectedCowIds.includes(checkbox.value)) {
                    checkbox.checked = true;
                }
            });
            updateBadge();
        }

        // ── Panel солих (Өвчлөл / Вакцин / Паразит) ───────────────────────
        function showSidePanel(type) {
            const panels = ['illness', 'vaccine', 'parasite'];
            panels.forEach(p => {
                document.getElementById(p + '-panel').classList.toggle('hidden', p !== type);
            });

            const btnMap = {
                illness:  document.getElementById('btn-illness-panel'),
                vaccine:  document.getElementById('btn-vaccine-panel'),
                parasite: document.getElementById('btn-parasite-panel'),
            };
            Object.entries(btnMap).forEach(([key, btn]) => {
                if (!btn) return;
                if (key === type) {
                    btn.classList.add('text-blue-700', 'border-blue-600', 'bg-white');
                    btn.classList.remove('text-gray-500', 'border-transparent');
                } else {
                    btn.classList.remove('text-blue-700', 'border-blue-600', 'bg-white');
                    btn.classList.add('text-gray-500', 'border-transparent');
                }
            });
        }

        // ── Вакцин форм submit — selected_ids нэмнэ ──────────────
        document.addEventListener('DOMContentLoaded', function () {
            const vaccForm = document.getElementById('vaccine-form');
            if (vaccForm) {
                vaccForm.addEventListener('submit', function (e) {
                    this.querySelectorAll('input[name="selected_ids"]').forEach(n => n.remove());
                    if (selectedCowIds.length === 0) {
                        alert('Мал сонгоогүй байна!');
                        e.preventDefault();
                        return;
                    }
                    selectedCowIds.forEach(id => {
                        const inp = document.createElement('input');
                        inp.type = 'hidden';
                        inp.name = 'selected_ids';
                        inp.value = id;
                        this.appendChild(inp);
                    });
                    setTimeout(() => localStorage.removeItem('selectedCowIds'), 500);
                });
            }

            // ── Паразит форм submit — selected_ids нэмнэ ─────────
            const parasiteForm = document.getElementById('parasite-form');
            if (parasiteForm) {
                parasiteForm.addEventListener('submit', function (e) {
                    this.querySelectorAll('input[name="selected_ids"]').forEach(n => n.remove());
                    if (selectedCowIds.length === 0) {
                        alert('Мал сонгоогүй байна!');
                        e.preventDefault();
                        return;
                    }
                    selectedCowIds.forEach(id => {
                        const inp = document.createElement('input');
                        inp.type = 'hidden';
                        inp.name = 'selected_ids';
                        inp.value = id;
                        this.appendChild(inp);
                    });
                    setTimeout(() => localStorage.removeItem('selectedCowIds'), 500);
                });
            }
        });

        // ── Badge болон хоёр товчийг нэгэн зэрэг шинэчлэх ───────
        function updateBadge() {
            const badge       = document.getElementById('selected-badge');
            const submitBtn   = document.getElementById('submit-btn');
            const vaccBtn     = document.getElementById('submit-vaccine-btn');
            const parasiteBtn = document.getElementById('submit-parasite-btn');
            if (!badge) return;

            if (selectedCowIds.length > 0) {
                badge.innerHTML = `Сонгогдсон: ${selectedCowIds.length} мал`;
                badge.className = 'mb-4 bg-blue-600 text-white px-3 py-2 rounded-lg text-sm font-bold text-center';
                if (submitBtn) {
                    submitBtn.disabled = false;
                    submitBtn.classList.remove('opacity-50', 'cursor-not-allowed');
                    submitBtn.innerHTML = `🚀 ${selectedCowIds.length} МАЛД АКТ ҮҮСГЭХ`;
                }
                if (vaccBtn) {
                    vaccBtn.disabled = false;
                    vaccBtn.classList.remove('opacity-50', 'cursor-not-allowed');
                    vaccBtn.innerHTML = `💉 ${selectedCowIds.length} МАЛД ВАКЦИН БҮРТГЭХ`;
                }
                if (parasiteBtn) {
                    parasiteBtn.disabled = false;
                    parasiteBtn.classList.remove('opacity-50', 'cursor-not-allowed');
                    parasiteBtn.innerHTML = `🐛 ${selectedCowIds.length} МАЛД ТУУЛГА БҮРТГЭХ`;
                }
                localStorage.removeItem('selectedCowIds');
            } else {
                badge.innerHTML = 'Мал сонгогдоогүй байна';
                badge.className = 'mb-4 bg-blue-50 text-blue-700 px-3 py-2 rounded-lg text-sm font-bold text-center';
                if (submitBtn) {
                    submitBtn.disabled = true;
                    submitBtn.classList.add('opacity-50', 'cursor-not-allowed');
                    submitBtn.innerHTML = '💾 МАЛ СОНГОНО УУ';
                }
                if (vaccBtn) {
                    vaccBtn.disabled = true;
                    vaccBtn.classList.add('opacity-50', 'cursor-not-allowed');
                    vaccBtn.innerHTML = '💉 МАЛ СОНГОНО УУ';
                }
                if (parasiteBtn) {
                    parasiteBtn.disabled = true;
                    parasiteBtn.classList.add('opacity-50', 'cursor-not-allowed');
                    parasiteBtn.innerHTML = '🐛 МАЛ СОНГОНО УУ';
                }
            }
        }

        document.addEventListener('change', function(e) {
            if (e.target.classList.contains('cow-checkbox')) {
                const id = e.target.value;
                if (e.target.checked) {
                    if (!selectedCowIds.includes(id)) selectedCowIds.push(id);
                } else {
                    selectedCowIds = selectedCowIds.filter(item => item !== id);
                }
                localStorage.setItem('selectedCowIds', JSON.stringify(selectedCowIds));
                updateBadge();
                checkSelectAllStatus();
            }
        });

        const selectAllCheckbox = document.getElementById('selectAll');
        if (selectAllCheckbox) {
            selectAllCheckbox.addEventListener('change', function() {
                const pageCheckboxes = document.querySelectorAll('.cow-checkbox');
                pageCheckboxes.forEach(checkbox => {
                    checkbox.checked = this.checked;
                    const id = checkbox.value;
                    if (this.checked) {
                        if (!selectedCowIds.includes(id)) selectedCowIds.push(id);
                    } else {
                        selectedCowIds = selectedCowIds.filter(item => item !== id);
                    }
                });
                localStorage.setItem('selectedCowIds', JSON.stringify(selectedCowIds));
                updateBadge();
            });
        }

        function checkSelectAllStatus() {
            const pageCheckboxes = document.querySelectorAll('.cow-checkbox');
            if (pageCheckboxes.length === 0 || !selectAllCheckbox) return;
            selectAllCheckbox.checked = Array.from(pageCheckboxes).every(cb => cb.checked);
        }

        document.getElementById('main-vet-form').addEventListener('submit', function(e) {
            this.querySelectorAll('input[name="selected_ids"]').forEach(n => n.remove());
            if (selectedCowIds.length === 0) {
                alert("Мал сонгоогүй байна!");
                e.preventDefault();
                return;
            }
            selectedCowIds.forEach(id => {
                const input = document.createElement('input');
                input.type = 'hidden'; input.name = 'selected_ids'; input.value = id;
                this.appendChild(input);
            });
            setTimeout(() => localStorage.removeItem('selectedCowIds'), 500);
        });

        document.addEventListener('DOMContentLoaded', function() {
            updateCheckboxes();
            checkSelectAllStatus();

            const quickSearch = document.getElementById('quickSearch');
            const tableRows = Array.from(document.querySelectorAll('tbody tr'));
            let timeout = null;

            if (quickSearch) {
                quickSearch.addEventListener('input', function() {
                    clearTimeout(timeout);
                    timeout = setTimeout(() => {
                        const searchTerm = this.value.toLowerCase();
                        tableRows.forEach(row => {
                            if (row.cells.length > 1) {
                                const text = row.cells[1].textContent.toLowerCase();
                                row.style.display = text.includes(searchTerm) ? "" : "none";
                            }
                        });
                    }, 200);
                });
            }
        });
    
        async function updateRecordStatus(recordId, newStatus) {
            const selectEl = document.getElementById(`status-select-${recordId}`);
            const row = selectEl.closest('tr');
            
            const formData = new FormData();
            formData.append('record_id', recordId);
            formData.append('status', newStatus);
            formData.append('csrfmiddlewaretoken', '{{ csrf_token }}');

            try {
                const response = await fetch("{% url 'update_record_status' %}", {
                    method: 'POST',
                    body: formData,
                    headers: { 'X-Requested-With': 'XMLHttpRequest' }
                });
                const data = await response.json();

                if (data.success) {
                    if (newStatus === 'died') {
                        // 1. Сонголтын өнгийг улаан болгох
                        updateSelectColor(selectEl, 'died');
                        
                        // 2. Мөрийг бүхэлд нь идэвхгүй болгох
                        // row.closest('tr')-ээр тухайн мөрийг барьж авна
                        const row = selectEl.closest('tr');
                        
                        // Харагдах байдлыг сааралтуулж, бүдгэрүүлнэ
                        row.style.opacity = '0.6';
                        row.style.filter = 'grayscale(100%)';
                        row.style.backgroundColor = '#f3f4f6';
                        
                        // Ямар ч клик, үйлдэл авахгүй болгож түгжинэ
                        row.style.pointerEvents = 'none';
                        row.style.userSelect = 'none';
                        
                        // Сонголтыг өөрийг нь идэвхгүй (readonly) болгох
                        selectEl.disabled = true;

                        // "Зураг нэмэх" label-ийг нуух (илүү найдвартай болгох үүднээс)
                        const uploadLabel = row.querySelector('label');
                        if (uploadLabel) uploadLabel.style.display = 'none';

                    } else if (newStatus === 'recovered') {
                        // Эдгэрсэн бол ажлын жагсаалтаас шууд хасах
                        selectEl.closest('tr').remove();
                    } else {
                        updateSelectColor(selectEl, newStatus);
                    }
                } else {
                    alert("Алдаа гарлаа: " + data.error);
                }
            } catch (error) {
                console.error('Error:', error);
            }
        }
    
        function toggleDetail(id) {
            const el = document.getElementById(id);
            const icon = document.getElementById('icon-' + id.split('-')[1]);
            
            if (el.classList.contains('hidden')) {
                el.classList.remove('hidden');
                if(icon) icon.style.transform = 'rotate(180deg)';
            } else {
                el.classList.add('hidden');
                if(icon) icon.style.transform = 'rotate(0deg)';
            }
        }
    
        async function manageImage(action, imgIdOrInput, ctype, recordId = null) {
            // let url = "{% url 'universal_image_handler' 'ACTION_PLACEHOLDER' %}";
            // url = url.replace('ACTION_PLACEHOLDER', action);
            // let formData = new FormData();
            // formData.append('ctype', ctype);

            // // --- УСТГАХ ҮЙЛДЭЛ ---
            // if (action === 'delete') {
            //     if (!confirm('Зургийг устгах уу?')) return;
            //     formData.append('img_id', imgIdOrInput);
            // } 
            // // --- ТАЙЛБАР ЗАСАХ ҮЙЛДЭЛ ---
            // else if (action === 'update_caption') {
            //     const newCaption = document.getElementById('edit-caption-input').value;
            //     const btn = document.getElementById('save-caption-btn');
            //     btn.disabled = true;
            //     btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i>';

            //     const caption = document.getElementById(`${ctype}-caption-${imgIdOrInput}`).value;
            //     formData.append('img_id', imgIdOrInput);
            //     formData.append('caption', newCaption);
            // }
            // // --- ШИНЭЭР ХАДГАЛАХ (UPLOAD) ҮЙЛДЭЛ ---
            // else if (action === 'upload') {
            //     // imgIdOrInput нь энэ тохиолдолд <input type="file">-ийн утга байна
            //     const files = imgIdOrInput.files;
            //     if (!files.length) return;
                
            //     formData.append('image', files[0]); // Нэг нэгээр нь илгээнэ гэж тооцов
            //     formData.append('record_id', recordId);
            //     formData.append('caption', 'Шинэ зураг');
            // }

            // try {
            //     const res = await fetch(url, {
            //         method: 'POST',
            //         headers: { 'X-Requested-With': 'XMLHttpRequest', 'X-CSRFToken': '{{ csrf_token }}' },
            //         body: formData
            //     });
            //     const data = await res.json();

            //     if (data.success) {
            //         if (action === 'delete') document.getElementById(`${ctype}-img-wrapper-${imgIdOrInput}`).remove();
            //         if (action === 'upload') {
            //             // Шинээр нэмэгдсэн зургийг UI дээр зурах (Таны insertAdjacentHTML код)
            //             renderNewImage(data, ctype);
            //         }
            //         if (action === 'update_caption'){ 
            //             const imgWrapper = document.getElementById(`img-wrapper-${imgId}`);
            //             if (imgWrapper) {
            //                 const imgElement = imgWrapper.querySelector('img');
            //                 imgElement.title = data.caption;
            //                 const imgUrl = imgElement.src;
            //                 imgElement.setAttribute('onclick', `showImageDetail('${imgUrl}', '${data.caption.replace(/'/g, "\\'")}', '${imgId}')`);
            //             }
            //             document.getElementById('detail-modal').remove();

            //             alert('Хадгалагдлаа');
            //         }
            //     } else {
            //         alert("Алдаа: " + data.error);
            //     }
            // } catch (e) { console.error(e); }
            
            const BASE_URL = "{% url 'universal_image_handler' 'ACTION_PLACEHOLDER' %}";

            // ── УСТГАХ ──────────────────────────────────────────────
            if (action === 'delete') {
                if (!confirm('Зургийг устгах уу?')) return;
                const fd = new FormData();
                fd.append('ctype', ctype);
                fd.append('img_id', imgIdOrInput);
                fd.append('csrfmiddlewaretoken', '{{ csrf_token }}');
                try {
                    const res  = await fetch(BASE_URL.replace('ACTION_PLACEHOLDER', 'delete'), { method: 'POST', body: fd });
                    const data = await res.json();
                    if (data.success) {
                        // health → img-wrapper-ID, exit → exit-img-wrapper-ID
                        const prefix  = ctype === 'health' ? 'img-wrapper' : 'exit-img-wrapper';
                        const wrapper = document.getElementById(`${prefix}-${imgIdOrInput}`);
                        if (wrapper) wrapper.remove();
                    } else {
                        alert('Устгахад алдаа: ' + (data.error || ''));
                    }
                } catch (e) { console.error(e); }

            // ── ТАЙЛБАР ЗАСАХ ───────────────────────────────────────
            } else if (action === 'update_caption') {
                const imgId     = imgIdOrInput;
                const captionEl = document.getElementById('edit-caption-input');
                const saveBtn   = document.getElementById('save-caption-btn');
                if (!captionEl) return;
                const newCaption = captionEl.value;

                saveBtn.disabled = true;
                saveBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i>';

                const fd = new FormData();
                fd.append('ctype',   ctype);
                fd.append('img_id',  imgId);
                fd.append('caption', newCaption);
                fd.append('csrfmiddlewaretoken', '{{ csrf_token }}');

                try {
                    const res  = await fetch(BASE_URL.replace('ACTION_PLACEHOLDER', 'update_caption'), { method: 'POST', body: fd });
                    const data = await res.json();
                    if (data.success) {
                        const prefix  = ctype === 'health' ? 'img-wrapper' : 'exit-img-wrapper';
                        const wrapper = document.getElementById(`${prefix}-${imgId}`);
                        if (wrapper) {
                            const img = wrapper.querySelector('img');
                            if (img) {
                                const safeCaption = newCaption.replace(/'/g, "\\'");
                                img.title = newCaption;
                                img.setAttribute('onclick', `showImageDetail('${img.src}', '${safeCaption}', '${imgId}', '${ctype}')`);
                            }
                        }
                        const modal = document.getElementById('detail-modal');
                        if (modal) modal.remove();
                    } else {
                        alert('Хадгалахад алдаа: ' + (data.error || ''));
                    }
                } catch (e) {
                    console.error(e);
                } finally {
                    saveBtn.disabled = false;
                    saveBtn.innerHTML = 'Хадгалах';
                }

            // ── ОЛОН ЗУРАГ НЭГЭН ЗЭРЭГ UPLOAD ──────────────────────
            } else if (action === 'upload') {
                const fileInput = imgIdOrInput;
                const files     = Array.from(fileInput.files);
                if (!files.length) return;

                const containerPrefix = ctype === 'health' ? 'img-container' : 'exit-img-container';
                const container = document.getElementById(`${containerPrefix}-${recordId}`);
                const wrapperPrefix  = ctype === 'health' ? 'img-wrapper' : 'exit-img-wrapper';
                const borderColor    = ctype === 'health' ? 'border-gray-200' : 'border-red-200';

                for (const file of files) {
                    const fd = new FormData();
                    fd.append('ctype',     ctype);
                    fd.append('record_id', recordId);
                    fd.append('image',     file);
                    fd.append('caption',   '');
                    fd.append('csrfmiddlewaretoken', '{{ csrf_token }}');

                    try {
                        const res  = await fetch(BASE_URL.replace('ACTION_PLACEHOLDER', 'upload'), { method: 'POST', body: fd });
                        const data = await res.json();
                        if (data.success && container) {
                            const placeholder = container.querySelector('span.italic');
                            if (placeholder) placeholder.remove();

                            const safeCaption = (data.caption || '').replace(/'/g, "\\'");
                            const div = document.createElement('div');
                            div.className = 'relative group';
                            div.id = `${wrapperPrefix}-${data.image_id}`;
                            div.innerHTML = `
                                <img src="${data.image_url}"
                                    title="${safeCaption}"
                                    onclick="showImageDetail('${data.image_url}', '${safeCaption}', '${data.image_id}', '${ctype}')"
                                    class="h-10 w-10 rounded object-cover cursor-zoom-in border ${borderColor} hover:scale-105 transition-transform">
                                <button onclick="manageImage('delete', '${data.image_id}', '${ctype}')"
                                    class="absolute -top-1 -right-1 bg-red-500 text-white rounded-full w-4 h-4 text-[8px] opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                                    <i class="fa-solid fa-x"></i>
                                </button>`;
                            container.appendChild(div);
                        } else if (!data.success) {
                            alert('Зураг хадгалахад алдаа: ' + (data.error || ''));
                        }
                    } catch (e) { console.error(e); }
                }
                fileInput.value = '';
            }
        }
    </script>

    <script>
        // 1. JSON өгөгдлийг найдвартай авах (|default:"[]" нэмэх нь JS алдаанаас сэргийлнэ)
        const diagnosisData = {{ diagnosis_json|safe|default:"[]" }};
        const vaccineData = {{ vaccine_json|safe|default:"[]" }};

        document.addEventListener('DOMContentLoaded', function() {
            const actionSelect = document.querySelector('select[name="action_type"]');
            const diagnosisSelect = document.querySelector('select[name="diagnosis"]');
            const label = document.querySelector('label[for="id_diagnosis"]');

            function updateOptions() {
                const val = actionSelect.value;
                diagnosisSelect.innerHTML = '<option value="">--- Сонгоно уу ---</option>';
                
                let targetData = [];
                if (val === 'VACCINE') {
                    targetData = vaccineData;
                    if(label) label.innerText = "Вакцин сонгох";
                } else {
                    targetData = diagnosisData;
                    if(label) label.innerText = "Онош / Шалтгаан";
                }

                targetData.forEach(item => {
                    const opt = document.createElement('option');
                    opt.value = item.id;
                    opt.text = item.name;
                    diagnosisSelect.appendChild(opt);
                });
            }

            // Үйлдэл солигдох бүрт ажиллана
            actionSelect.addEventListener('change', updateOptions);
            
            // Хуудас анх ачаалагдахад ажиллуулж сонголтыг бэлдэх
            updateOptions();
        });
    </script>
    
    <!-- Chart.js -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
    <script>
        // ============ TAB SWITCHING ============
        function switchTab(tabId) {
            document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
            document.querySelectorAll('.tab-btn').forEach(btn => {
                btn.classList.remove('text-blue-700', 'border-blue-600', 'bg-white');
                btn.classList.add('text-gray-500', 'border-transparent');
            });
            document.getElementById(tabId).classList.remove('hidden');
            const activeBtn = document.getElementById('btn-' + tabId);
            if (activeBtn) {
                activeBtn.classList.add('text-blue-700', 'border-blue-600', 'bg-white');
                activeBtn.classList.remove('text-gray-500', 'border-transparent');
            }
            // URL-д tab хадгалах
            const url = new URL(window.location);
            url.searchParams.set('tab', tabId);
            window.history.replaceState({}, '', url);
            // Тайлан tab нэгдүгээр удаа нээгдэхэд график зурах
            if (tabId === 'tab-report' && !window._chartsDrawn) {
                window._chartsDrawn = true;
                drawCharts();
            }
        }

        document.addEventListener('DOMContentLoaded', function () {
            const urlParams = new URLSearchParams(window.location.search);
            const savedTab = urlParams.get('tab') || 'tab-records';
            switchTab(savedTab);
        });

        // ============ CHART.JS ГРАФИКУУД ============
        function drawCharts() {
            const COLORS = [
                '#3B82F6','#10B981','#F59E0B','#EF4444','#8B5CF6',
                '#06B6D4','#F97316','#84CC16','#EC4899','#6B7280'
            ];

            // 1. Оношоор — pie график, тооцоо slice дотор харагдана
            const diagLabels = [{% for d in diagnosis_summary %}"{{ d.diagnosis__name }}"{% if not forloop.last %},{% endif %}{% endfor %}];
            const diagData   = [{% for d in diagnosis_summary %}{{ d.total }}{% if not forloop.last %},{% endif %}{% endfor %}];
            if (diagLabels.length > 0) {
                const total = diagData.reduce((a, b) => a + b, 0);
                new Chart(document.getElementById('chart-diagnosis'), {
                    type: 'pie',
                    data: {
                        labels: diagLabels,
                        datasets: [{
                            data: diagData,
                            backgroundColor: COLORS.slice(0, diagLabels.length),
                            borderWidth: 2,
                            borderColor: '#fff'
                        }]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: {
                                position: 'bottom',
                                labels: {
                                    font: { size: 11 },
                                    // Нэрийг 20 тэмдэгтэд хязгаарлаж, тооцоог нэмнэ
                                    generateLabels: function(chart) {
                                        const ds = chart.data.datasets[0];
                                        return chart.data.labels.map((label, i) => {
                                            const short = label.length > 18 ? label.slice(0, 17) + '…' : label;
                                            return {
                                                text: `${short}  —  ${ds.data[i]} мал`,
                                                fillStyle: ds.backgroundColor[i],
                                                strokeStyle: '#fff',
                                                lineWidth: 2,
                                                index: i
                                            };
                                        });
                                    },
                                    padding: 10,
                                    boxWidth: 12,
                                    boxHeight: 12,
                                }
                            },
                            tooltip: {
                                callbacks: {
                                    label: function(ctx) {
                                        const pct = ((ctx.parsed / total) * 100).toFixed(1);
                                        return `  ${ctx.label}: ${ctx.parsed} мал (${pct}%)`;
                                    }
                                }
                            },
                            // Slice дотор тоо харуулах custom plugin
                            datalabels: false
                        }
                    },
                    plugins: [{
                        id: 'pieLabels',
                        afterDraw(chart) {
                            const { ctx, data } = chart;
                            const ds = chart.getDatasetMeta(0).data;
                            ctx.save();
                            ds.forEach((arc, i) => {
                                const { x, y } = arc.tooltipPosition();
                                const val = data.datasets[0].data[i];
                                const pct = ((val / total) * 100).toFixed(0);
                                // Хэтэрхий жижиг slice дээр текст хэвлэхгүй
                                if (parseFloat(pct) < 5) return;
                                ctx.fillStyle = '#fff';
                                ctx.font = 'bold 12px sans-serif';
                                ctx.textAlign = 'center';
                                ctx.textBaseline = 'middle';
                                ctx.fillText(`${val}`, x, y - 7);
                                ctx.font = '10px sans-serif';
                                ctx.fillText(`${pct}%`, x, y + 7);
                            });
                            ctx.restore();
                        }
                    }]
                });
            } else {
                document.getElementById('chart-diagnosis').parentElement.innerHTML += '<p class="text-center text-gray-400 text-xs py-4">Өгөгдөл байхгүй</p>';
            }

            // 2. Вакцинаар
            const vacLabels = [{% for v in vaccine_summary %}"{{ v.vaccine__name }}"{% if not forloop.last %},{% endif %}{% endfor %}];
            const vacData   = [{% for v in vaccine_summary %}{{ v.total }}{% if not forloop.last %},{% endif %}{% endfor %}];
            if (vacLabels.length > 0) {
                new Chart(document.getElementById('chart-vaccine'), {
                    type: 'bar',
                    data: {
                        labels: vacLabels,
                        datasets: [{ label: 'Малын тоо', data: vacData,
                            backgroundColor: '#10B981', borderRadius: 6 }]
                    },
                    options: { responsive: true, plugins: { legend: { display: false } },
                        scales: { y: { beginAtZero: true, ticks: { stepSize: 1 } } } }
                });
            } else {
                document.getElementById('chart-vaccine').parentElement.innerHTML += '<p class="text-center text-gray-400 text-xs py-4">Өгөгдөл байхгүй</p>';
            }

            // 3. Хорогдлын төрлөөр — pie + slice дотор тоо/хувь
            const exitLabels = [{% for e in exit_type_summary %}"{{ e.exit_type }}"{% if not forloop.last %},{% endif %}{% endfor %}];
            const exitData   = [{% for e in exit_type_summary %}{{ e.total }}{% if not forloop.last %},{% endif %}{% endfor %}];
            const exitNames  = { 'DEATH': '💀 Хорогдол', 'SLAUGHTER': '🔪 Нядалгаа', 'SALE': '💰 Борлуулалт', 'LOST': '❓ Гээгдсэн' };
            if (exitLabels.length > 0) {
                const exitTotal = exitData.reduce((a, b) => a + b, 0);
                new Chart(document.getElementById('chart-exit'), {
                    type: 'pie',
                    data: {
                        labels: exitLabels.map(l => exitNames[l] || l),
                        datasets: [{ data: exitData,
                            backgroundColor: ['#EF4444','#6B7280','#3B82F6','#F59E0B'],
                            borderWidth: 2, borderColor: '#fff' }]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: {
                                position: 'bottom',
                                labels: {
                                    font: { size: 11 },
                                    generateLabels: function(chart) {
                                        const ds = chart.data.datasets[0];
                                        return chart.data.labels.map((label, i) => ({
                                            text: `${label}  —  ${ds.data[i]} мал`,
                                            fillStyle: ds.backgroundColor[i],
                                            strokeStyle: '#fff',
                                            lineWidth: 2,
                                            index: i
                                        }));
                                    },
                                    padding: 10, boxWidth: 12, boxHeight: 12
                                }
                            },
                            tooltip: {
                                callbacks: {
                                    label: function(ctx) {
                                        const pct = ((ctx.parsed / exitTotal) * 100).toFixed(1);
                                        return `  ${ctx.label}: ${ctx.parsed} мал (${pct}%)`;
                                    }
                                }
                            }
                        }
                    },
                    plugins: [{
                        id: 'exitPieLabels',
                        afterDraw(chart) {
                            const { ctx, data } = chart;
                            chart.getDatasetMeta(0).data.forEach((arc, i) => {
                                const { x, y } = arc.tooltipPosition();
                                const val = data.datasets[0].data[i];
                                const pct = ((val / exitTotal) * 100).toFixed(0);
                                if (parseFloat(pct) < 5) return;
                                ctx.save();
                                ctx.fillStyle = '#fff';
                                ctx.font = 'bold 12px sans-serif';
                                ctx.textAlign = 'center';
                                ctx.textBaseline = 'middle';
                                ctx.fillText(`${val}`, x, y - 7);
                                ctx.font = '10px sans-serif';
                                ctx.fillText(`${pct}%`, x, y + 7);
                                ctx.restore();
                            });
                        }
                    }]
                });
            } else {
                document.getElementById('chart-exit').parentElement.innerHTML += '<p class="text-center text-gray-400 text-xs py-4">Өгөгдөл байхгүй</p>';
            }

            // 4. Нийт бүртгэлийн төлөв ('died' байхгүй болсон)
            const statusLabels = ['🕒 Өвчтэй','💊 Эмчилж буй','✅ Эдгэрсэн','🚫 Тусгаарласан'];
            const statusData   = [
                {{ status_dict.sick|default:0 }},
                {{ status_dict.treating|default:0 }},
                {{ status_dict.recovered|default:0 }},
                {{ status_dict.quarantine|default:0 }}
            ];
            const hasStatus = statusData.some(v => v > 0);
            if (hasStatus) {
                const statusTotal = statusData.reduce((a, b) => a + b, 0);
                new Chart(document.getElementById('chart-status'), {
                    type: 'pie',
                    data: {
                        labels: statusLabels,
                        datasets: [{ data: statusData,
                            backgroundColor: ['#F59E0B','#3B82F6','#10B981','#8B5CF6'],
                            borderWidth: 2, borderColor: '#fff' }]
                    },
                    options: {
                        responsive: true,
                        plugins: {
                            legend: {
                                position: 'bottom',
                                labels: {
                                    font: { size: 11 },
                                    generateLabels: function(chart) {
                                        const ds = chart.data.datasets[0];
                                        return chart.data.labels.map((label, i) => ({
                                            text: `${label}  —  ${ds.data[i]} мал`,
                                            fillStyle: ds.backgroundColor[i],
                                            strokeStyle: '#fff',
                                            lineWidth: 2,
                                            index: i
                                        }));
                                    },
                                    padding: 10, boxWidth: 12, boxHeight: 12
                                }
                            },
                            tooltip: {
                                callbacks: {
                                    label: function(ctx) {
                                        const pct = ((ctx.parsed / statusTotal) * 100).toFixed(1);
                                        return `  ${ctx.label}: ${ctx.parsed} мал (${pct}%)`;
                                    }
                                }
                            }
                        }
                    },
                    plugins: [{
                        id: 'statusPieLabels',
                        afterDraw(chart) {
                            const { ctx, data } = chart;
                            chart.getDatasetMeta(0).data.forEach((arc, i) => {
                                const { x, y } = arc.tooltipPosition();
                                const val = data.datasets[0].data[i];
                                const pct = ((val / statusTotal) * 100).toFixed(0);
                                if (parseFloat(pct) < 5) return;
                                ctx.save();
                                ctx.fillStyle = '#fff';
                                ctx.font = 'bold 12px sans-serif';
                                ctx.textAlign = 'center';
                                ctx.textBaseline = 'middle';
                                ctx.fillText(`${val}`, x, y - 7);
                                ctx.font = '10px sans-serif';
                                ctx.fillText(`${pct}%`, x, y + 7);
                                ctx.restore();
                            });
                        }
                    }]
                });
            } else {
                document.getElementById('chart-status').parentElement.innerHTML += '<p class="text-center text-gray-400 text-xs py-4">Өгөгдөл байхгүй</p>';
            }
        }
    </script>
{% endblock %}