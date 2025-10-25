import requests
import pybreaker
import time

SERVICO_1_URL = "http://localhost:8081/"
SERVICO_2_URL = "http://localhost:8082/"
SERVICO_2_TOGGLE_URL = "http://localhost:8082/toggle"

cb = pybreaker.CircuitBreaker(fail_max=3, reset_timeout=5)


def chamar_servico_1_saudavel():
    """Chama o serviço que nunca falha."""
    print("\n--- [App] Chamando Serviço 1 (Saudável)...")
    try:
        response = requests.get(SERVICO_1_URL, timeout=2)
        response.raise_for_status()
        return response.text
    except Exception as e:
        return f"Erro inesperado no Serviço 1: {e}"


def chamar_servico_2_instavel():
    """Função que TENTA chamar o serviço 2."""
    print("   [Python->Go]: Tentando chamar http://localhost:8082/ ...")
    response = requests.get(SERVICO_2_URL, timeout=2)
    response.raise_for_status()
    return response.text


def get_fallback_response():
    """Resposta de fallback 'Hello World'."""
    return "Hello World (Fallback)"


def call_protected(call_name):
    """
    Função wrapper que faz a chamada protegida pelo Circuit Breaker
    e lida com todos os erros e logs de forma limpa.
    """
    print(f"\n--- [App] {call_name} ---")
    try:
        resultado = cb.call(chamar_servico_2_instavel)

    except pybreaker.CircuitBreakerError:
        if cb.current_state == 'open':
            print(
                f"   [Circuit Breaker]: 🛑 CIRCUITO ABERTO! (Falha rápida / Fail-Fast).")
        else:
            print(
                f"   [Circuit Breaker]: 🚫 CIRCUITO ABRIU/REABRIU! (Falha {cb.fail_counter}/{cb.fail_max}).")
        resultado = get_fallback_response()

    except requests.exceptions.HTTPError as e:
        print(f"   [Python]: Recebeu erro HTTP! {e.response.status_code}")
        print(
            f"   [Circuit Breaker]: Registrando falha ({cb.fail_counter}/{cb.fail_max})...")
        resultado = get_fallback_response()

    except requests.exceptions.ConnectionError:
        print(f"   [Python]: Erro de Conexão! O servidor Go está no ar?")
        print(
            f"   [Circuit Breaker]: Registrando falha ({cb.fail_counter}/{cb.fail_max})...")
        resultado = get_fallback_response()

    print(f"-> [App] Resultado para o usuário: {resultado}")
    print(
        f"   (Estado do Circuito: {cb.current_state} / Falhas: {cb.fail_counter})")
    return resultado


if __name__ == "__main__":

    print(f"Estado inicial do circuito: {cb.current_state}")

    print("\n" + "="*50)
    print("PARTE 1: O Serviço 2 está FALHANDO. O circuito vai ABRIR.")
    print("="*50)

    for i in range(5):
        call_protected(f"Tentativa {i+1}")
        time.sleep(1)

    print("\n" + "="*50)
    print(" LOG (PARTE 1):")
    print("1. Tentativas 1 e 2: Falharam (HTTP 500).")
    print("2. Tentativa 3: Falhou e ABRIU o circuito (🚫).")
    print("3. Tentativas 4 e 5: Falha Rápida (🛑). O Go não foi chamado.")
    print("="*50)

    print(
        f"\n--- [App] Esperando {cb.reset_timeout}s para o circuito ir para HALF-OPEN ---")
    time.sleep(cb.reset_timeout)

    print("\n" + "="*50)
    print("PARTE 2: A FALHA do HALF-OPEN")
    print(
        f"O circuito está {cb.current_state}. O serviço AINDA está quebrado.")
    print("="*50)

    call_protected(f"Tentativa 6 (Estado: {cb.current_state}, vai falhar)")

    print("\n A tentativa HALF-OPEN falhou!")
    print(f"O circuito voltou IMEDIATAMENTE para o estado 'OPEN'.")

    print(
        f"\n--- [App] Esperando MAIS {cb.reset_timeout}s para o HALF-OPEN de novo ---")
    time.sleep(cb.reset_timeout)

    print("\n" + "="*50)
    print("PARTE 3: A RECUPERAÇÃO (Segunda tentativa HALF-OPEN)")
    print(f"O circuito está {cb.current_state} de novo.")
    print("="*50)

    try:
        print(
            "\n--- [App] Simulando a recuperação do Serviço 2 (via /toggle)... ---")
        requests.get(SERVICO_2_TOGGLE_URL)
    except Exception as e:
        print(f"Erro ao tentar recuperar o serviço: {e}")

    call_protected(f"Tentativa 7 (Estado: {cb.current_state}, vai funcionar)")

    print("\n O circuito viu o sucesso, zerou as falhas e FECHOU de novo!")

    print("\n" + "="*50)
    print("PARTE 4: Teste Final (Circuito Fechado)")
    print("="*50)

    call_protected("Tentativa 8 (Circuito fechado)")

    print("\n" + "="*50)
    print("PARTE 5: Chamando o Serviço 1 (saudável)")
    print("="*50)

    resultado_1 = chamar_servico_1_saudavel()
    print(f"-> [App] Resultado para o usuário: {resultado_1}")
    print("\n--- FIM DA DEMONSTRAÇÃO ---")
