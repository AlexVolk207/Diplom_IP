import json # Импортируем библиотеку json для работы с JSON-файлами
import os # Импортируем библиотеку os для работы с операционной системой
import requests # Импортируем библиотеку requests для отправки HTTP-запросов к API


from dotenv import load_dotenv # Импортируем функцию load_dotenv из библиотеки python-dotenv

load_dotenv() # Вызываем функцию load_dotenv() для поиска файла .env в папке проекта и загрузки переменных из него

TOKEN = os.getenv('YANDEX_DISK_TOKEN') # функция, которая возвращает значение переменной по её имени

if not TOKEN: # Проверяем, что токен был успешно загружен из файла .env
    raise RuntimeError('Яндекс-диск токен не установлен. Проверьте файл .env')


class IpService: # Класс для получения текущего внешнего IP-адреса через сервис ipify.
    def __init__(self):
        self.url = 'https://api.ipify.org' # Сохраняем адрес API сервиса ipify в переменную self.url

    def get_ip(self):
        response = requests.get(self.url, params={'format': 'json'}) # Отправляем GET-запрос к API ipify
        response.raise_for_status() # Проверяем, что запрос прошёл успешно (код ответа 200-299)
        return response.json()['ip']


class GeoService: # Класс для получения геолокации по IP-адресу через сервис ipinfo
    def __init__(self):
        self.url = 'https://ipinfo.io'

    def get_geo(self, ip):
        url = f'{self.url}/{ip}/geo' # Формируем полный URL, подставляя IP-адрес в строку
        response = requests.get(url) # Отправляем GET-запрос по сформированному URL
        response.raise_for_status() # Проверяем, что запрос прошёл успешно
        return response.json()


class YD: # Класс для работы с Яндекс.Диском через REST API.
    def __init__(self, token):
        self.token = token # Сохраняем токен в переменную объекта
        self.headers = {'Authorization': f'OAuth {self.token}'} # Формируем заголовки HTTP-запроса
        self.base_url = 'https://cloud-api.yandex.net' # Базовый URL API Яндекс.Диска

    def create_folder(self, path): # Создаёт новую папку на Яндекс.Диске.
        response = requests.put( # Отправляем PUT-запрос к API для создания ресурса (папки)
            f'{self.base_url}/v1/disk/resources',
            headers=self.headers,
            params={'path': path}
        )

        return 200 <= response.status_code < 300 # Проверяем, что код ответа находится в диапазоне 200-299

    def get_upload_url(self, path):
        response = requests.get( # Отправляем GET-запрос для получения ссылки на загрузку
            f'{self.base_url}/v1/disk/resources/upload',
            headers=self.headers,
            params={'path': path, 'overwrite': 'true'}
        )

        response.raise_for_status() # Проверяем, что запрос прошёл успешно
        return response.json()['href']

    def upload_file(self, file_path, disk_path): # Загружаем локальный файл на Яндекс.Диск.
        upload_url = self.get_upload_url(disk_path) # Сначала получаем временную ссылку для загрузки файла
        with open(file_path, 'rb') as f: # Открываем файл на компьютере в режиме чтения бинарных данных ('rb')
            upload_response = requests.put(upload_url, data=f) # Отправляем PUT-запрос по полученной ссылке
        return 200 <= upload_response.status_code < 300 # Проверяем, что загрузка прошла успешно

    def delete_folder(self, path): # Удаляем папку с Яндекс.Диска.
        response = requests.delete( # Отправляем DELETE-запрос для удаления ресурса
            f'{self.base_url}/v1/disk/resources',
            headers=self.headers,
            params={'path': path, 'permanently': 'true'}
        )

        return 200 <= response.status_code < 300

def main(): # Функция для  выполнения всех шагов по заданию
    ip_service = IpService() # Шаг 1 - Получаем IP-адрес
    ip = ip_service.get_ip() # Вызываем метод get_ip() — он отправляет запрос к ipify и возвращает наш IP

    print(f'Ваш IP-адрес: {ip}') # Выводим IP-адрес в консоль для проверки работы программы
    print(f'Токен: {TOKEN[:10]}...')  # Токен спрятан в файле .env, но выводим первые 10 символов для проверки токена

    geo_service = GeoService() # Шаг 2 - Получаем геолокацию по IP
    geo_data = geo_service.get_geo(ip) # Вызываем метод get_geo(), передавая ему наш IP-адрес

    print(f'Город: {geo_data.get("city", "неизвестно")}') # Выводим город в консоль для проверки

    # Шаг 3 - Сохраняем данные в JSON-файл
    data = {'ip': ip, **geo_data} # Создаём словарь с данными, которые хотим сохранить
    json_filename = 'ip_info.json' # Имя файла, в который будем сохранять данные
    with open(json_filename, 'w', encoding='utf-8') as f: # Открываем файл для записи в текстовом режиме ('w')
        json.dump(data, f, ensure_ascii=False, indent=4) # Записываем словарь data в файл в формате JSON

    print(f'Данные сохранены в файл {json_filename}')

    # Шаг 4 - Загружаем файл на Яндекс.Диск
    yd = YD(TOKEN) # Создаём объект класса YD, передавая ему токен из переменной TOKEN
    folder_name = 'IpDetector' # Имя папки на Яндекс.Диске, куда будем сохранять файл
    folder_created = yd.create_folder(folder_name) # Вызываем метод create_folder() для создания папки на Яндекс.Диске

    if folder_created: # Проверяем результат создания папки
        print(f'Папка "{folder_name}" на Яндекс.Диске готова.')
    else:
        print(f'Не удалось создать папку "{folder_name}".')

    disk_file_path = f'{folder_name}/{json_filename}' # Формируем полный путь к файлу на Яндекс.Диске
    upload_success = yd.upload_file(json_filename, disk_file_path) # Вызываем метод upload_file() для загрузки файла на Диск

    if upload_success: # Проверяем результат загрузки
        print(f'Файл успешно загружен на Яндекс.Диск: {disk_file_path}')
    else:
        print('Ошибка при загрузке файла на Яндекс.Диск.')

    os.remove(json_filename) # Шаг 5 - Удаляем локальный файл
    print('Локальный файл удалён.')


if __name__ == '__main__':
    main()